#include "burner.h"
#include "latency_trace.h"
#include <fcntl.h>
#include <io.h>

namespace LatencyTrace {
namespace {
constexpr unsigned Capacity = 524288;
struct Row {
	Tick tick;
	Stamp frame;
	Event event;
	int a, b, c;
};
struct PadState { bool seen; unsigned buttons; };

const char* const Names[] = {
	"frame", "outcome", "video_config", "audio_config", "run_config",
	"input_start", "input_end", "device_sample", "device_change",
	"emu_start", "emu_end", "cps_ports", "cps_port_change", "cps_read",
	"cps_draw_start", "cps_draw_end", "video_frame_start", "video_frame_end",
	"upload_start", "upload_end", "gpu_draw_start", "gpu_draw_end",
	"paint_start", "paint_end", "present_start", "present_end",
	"pace_wait", "dwm_wait", "audio_wait", "audio_buffer",
	"dxgi_config", "backend_wait", "probe_config", "image_probe",
	"pace_end", "input_map_start", "input_map_end", "device_poll_start", "device_poll_end",
	"d3d11_output", "d3d11_surface", "runahead", "cps_object_latch", "cps_object_draw", "cps_memory"
};
static_assert(sizeof(Names) / sizeof(Names[0]) == static_cast<unsigned>(Event::CpsMemory) + 1,
	"Update CSV event names along with Event");

Row* rows;
bool compact;
char captures[512];
unsigned count, lost, nextFrame;
Stamp pending;
bool pendingNeedsPaint;
Tick frequency, origin, audioWait;
unsigned audioWaitCount;
struct AudioSample { Tick time; int backend, used, capacity; } audio;
PadState pads[2][64];
bool portsSeen;
unsigned previousPorts, readMask;
wchar_t path[32768];
char gameName[64];
int probeX, probeY, probeWidth, probeHeight;

Tick Now()
{
	LARGE_INTEGER counter;
	QueryPerformanceCounter(&counter);
	return counter.QuadPart;
}

void Record(Tick time, Event event, int a = 0, int b = 0, int c = 0)
{
	if (compact && event != Event::Frame && event != Event::AudioBuffer &&
        event != Event::Outcome && event != Event::PresentEnd) return;
    if (count < Capacity) {
		rows[count++] = {time - origin, current, event, a, b, c};
	} else if (lost != ~0u) {
		++lost;
	}
}
}

bool enabled;
bool probeEnabled;
Stamp current;

bool Start()
{
	wchar_t value[32768];
	const DWORD size = GetEnvironmentVariableW(L"FBNEO_LATENCY_CSV", value, _countof(value));
	if (!size) return true;
	const DWORD resolved = size < _countof(value)
		? GetFullPathNameW(value, _countof(path), path, NULL) : 0;
	LARGE_INTEGER ticks;
	if (!resolved || resolved >= _countof(path) || !QueryPerformanceFrequency(&ticks)) return false;
	wchar_t probe[64], extra;
	const DWORD probeSize = GetEnvironmentVariableW(L"FBNEO_LATENCY_PROBE", probe, _countof(probe));
	if (probeSize && (probeSize >= _countof(probe) ||
		swscanf(probe, L"%d,%d,%d,%d%c", &probeX, &probeY, &probeWidth, &probeHeight, &extra) != 4 ||
		probeX < 0 || probeX > 32767 || probeY < 0 || probeY > 32767 ||
		probeWidth < 1 || probeWidth > 384 || probeHeight < 1 || probeHeight > 224)) return false;
	compact = GetEnvironmentVariableA("FBNEO_SOAK", NULL, 0) != 0;
    if (GetEnvironmentVariableA("FBNEO_TEST_CAPTURE", captures, sizeof(captures)) >= sizeof(captures)) return false;
    rows = static_cast<Row*>(VirtualAlloc(NULL, sizeof(Row) * Capacity,
		MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE));
	if (!rows) return false;
	// Commit working pages before recording to avoid first-touch faults on input.
	memset(rows, 0, sizeof(Row) * Capacity);
	frequency = ticks.QuadPart;
	origin = Now();
	enabled = true;
	probeEnabled = probeSize != 0;
	return true;
}

bool Stop()
{
	if (!enabled) return true;
	Invalidate();
	enabled = false;
	probeEnabled = false;
	HANDLE file = CreateFileW(path, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
	int fd = file == INVALID_HANDLE_VALUE ? -1 : _open_osfhandle(reinterpret_cast<intptr_t>(file), _O_BINARY);
	FILE* stream = fd < 0 ? NULL : _fdopen(fd, "wb");
	bool ok = false;
	if (stream) {
		fprintf(stream, "frame,emu_frame,event,qpc,a,b,c,game\n");
		// Frame rows retain relative ticks. The metadata carries the origin for ETW correlation.
		fprintf(stream, "0,0,metadata,%lld,2,%lld,%u,%s\n", origin, frequency, lost, gameName);
		for (unsigned i = 0; i < count; ++i) {
			const Row& row = rows[i];
			fprintf(stream, "%u,%u,%s,%lld,%d,%d,%d,\n", row.frame.id, row.frame.emu,
				Names[static_cast<unsigned>(row.event)], row.tick, row.a, row.b, row.c);
		}
		ok = !ferror(stream);
		if (fclose(stream) != 0) ok = false;
	} else if (fd >= 0) {
		_close(fd);
	} else if (file != INVALID_HANDLE_VALUE) {
		CloseHandle(file);
	}
	VirtualFree(rows, 0, MEM_RELEASE);
	rows = NULL;
	return ok;
}

Tick Clock() { return enabled ? Now() : 0; }

void Add(Event event, int a, int b, int c) { Record(Now(), event, a, b, c); }

void MarkAt(Tick tick, Event event, int a, int b, int c)
{
	if (tick && Recording()) Record(tick, event, a, b, c);
}

void BeginFrame(unsigned emu, const char* game)
{
	if (gameName[0] && strcmp(gameName, game)) return;
	if (!gameName[0]) snprintf(gameName, sizeof(gameName), "%s", game);
	current = {++nextFrame, emu};
	readMask = 0;
	Add(Event::Frame);
	if (audio.time) Record(audio.time, Event::AudioBuffer, audio.backend, audio.used, audio.capacity);
	if (audioWaitCount) {
		Add(Event::AudioWait, static_cast<int>(audioWait & 0xffffffff),
			static_cast<int>(audioWait >> 32), audioWaitCount);
		audioWait = 0;
		audioWaitCount = 0;
	}
}

void EndFrame(FrameOutcome outcome, bool paintAttempted)
{
	if (!Recording()) return;
	Add(Event::Outcome, static_cast<int>(outcome));
	if (outcome == FrameOutcome::Ready) {
		// Even after same-frame Present, the next call records the preceding frame's pacing wait.
		pending = current;
		pendingNeedsPaint = !paintAttempted;
	}
	current = {};
}

void BeginPaint()
{
	current = pending;
	pending = {};
	pendingNeedsPaint = false;
}

void EndPaint() { current = {}; }

void Invalidate()
{
	if (pending.id) {
		const bool unpresented = pendingNeedsPaint;
		BeginPaint();
		if (unpresented) Mark(Event::Outcome, static_cast<int>(FrameOutcome::Unpresented));
		EndPaint();
	}
	memset(pads, 0, sizeof(pads));
	portsSeen = false;
	audio = {};
	audioWait = 0;
	audioWaitCount = 0;
}

void Pad(Device device, unsigned slot, unsigned buttons, Tick acquired)
{
	const unsigned kind = static_cast<unsigned>(device);
	const Tick time = acquired ? acquired : Now();
	Record(time, Event::DeviceSample, kind, slot, buttons);
	if (kind > static_cast<unsigned>(Device::DirectInput) || slot >= 64) return;
	auto& state = pads[kind - 1][slot];
	if (state.seen && state.buttons != buttons) {
		Record(time, Event::DeviceChange, kind, slot, state.buttons ^ buttons);
	}
	state = {true, buttons};
}

void Ports(unsigned packed)
{
	const Tick time = Now();
	Record(time, Event::CpsPorts, packed);
	if (portsSeen && previousPorts != packed) {
		Record(time, Event::CpsPortChange, packed, previousPorts ^ packed);
	}
	portsSeen = true;
	previousPorts = packed;
}

bool FirstRead(unsigned slot)
{
	if (bBurnRunAheadFrame) return false;
	const unsigned bit = 1u << slot;
	if (readMask & bit) return false;
	readMask |= bit;
	return true;
}

void Probe(const unsigned char* pixels, int pitch, int bpp, int width, int height)
{
	if (bpp < 2 || bpp > 4 || pitch <= 0 || probeX > width - probeWidth ||
		probeY > height - probeHeight || probeX + probeWidth > pitch / bpp) return;

	// Offline branch diagnostics only. Never enabled in timing runs.
    if (captures[0] && width == 384 && height == 224 && (bpp == 4 || bpp == 2) && pitch >= width*bpp) {
        char token[32];
        snprintf(token, sizeof(token), ",%u,", current.id);
        if (strstr(captures, token) || (!strcmp(captures, "*") && current.id <= 5000)) {
            wchar_t dest[MAX_PATH];
            if (swprintf(dest, _countof(dest), L"frame-%u.bgra", current.id) > 0) {
                HANDLE dump = CreateFileW(dest, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
                if (dump != INVALID_HANDLE_VALUE) {
                    DWORD written;
                    for (int y = 0; y < height; y++) {
                        const auto* row = pixels + pitch*y;
                        unsigned rgb[384];
                        if (bpp == 2) {
                            for (int x=0;x<width;x++) {
                                unsigned v=row[2*x] | (row[2*x+1]<<8);
                                rgb[x]=0xff000000u | ((v&0xf800)<<8) | ((v&0x7e0)<<5) | ((v&31)<<3);
                            }
                            row = reinterpret_cast<const unsigned char*>(rgb);
                        }
                        WriteFile(dump,row,width*4,&written,NULL);
                    }
                    CloseHandle(dump);
                }
            }
        }
    }
    // Hash a bounded region of the CPU framebuffer before upload.
	unsigned long long hash = 14695981039346656037ull;
	for (int y = 0; y < probeHeight; ++y) {
		const auto* line = pixels + (probeY + y) * pitch + probeX * bpp;
		for (int x = 0; x < probeWidth * bpp; ++x) {
			hash = (hash ^ line[x]) * 1099511628211ull;
		}
	}
	Add(Event::ProbeConfig, probeX | (probeY << 16), probeWidth | (probeHeight << 16), bpp);
	Add(Event::ImageProbe, static_cast<int>(hash & 0xffffffff), static_cast<int>(hash >> 32));
}

void AudioState(int backend, int used, int capacity)
{
	if (enabled) audio = {Now(), backend, used, capacity};
}

void AudioWaited(Tick start)
{
	if (start) {
		audioWait += Now() - start;
		++audioWaitCount;
	}
}

void Waited(Event event, Tick start, Tick end)
{
	if (start && Recording()) {
		if (!end) end = Now();
		const Tick duration = end - start;
		Record(end, event, static_cast<int>(duration & 0xffffffff),
			static_cast<int>(duration >> 32), 1);
	}
}

bool SelfTest()
{
	if (!enabled) return false;
	AudioState(2, 128, 256);
	AudioWaited(Clock());
	BeginFrame(100, "trace_selftest");
	Pad(Device::XInput, 0, 0);
	Ports(0);
	EndFrame(FrameOutcome::Skipped);
	BeginFrame(101, "trace_selftest");
	MarkAt(Clock(), Event::PaceEnd);
	Mark(Event::InputStart);
	Mark(Event::InputMapStart);
	Mark(Event::DevicePollStart, static_cast<int>(Device::XInput), 0);
	const Tick acquired = EndDevicePoll(Device::XInput, 0, 0);
	Pad(Device::XInput, 0, 1, acquired);
	Mark(Event::InputMapEnd);
	Mark(Event::InputEnd);
	Mark(Event::EmulationStart);
	Ports(1);
	Mark(Event::CpsRead, 0, 254, 150);
	if (probeEnabled) {
		const unsigned char pixels[] = {0, 7, 8, 9};
		Probe(pixels, 4, 2, 2, 1);
	}
	Mark(Event::EmulationEnd);
	EndFrame(FrameOutcome::Ready);
	BeginPaint();
	Mark(Event::PaintStart);
	Present(Output::Dxgi, 1, 0, []() -> HRESULT { return S_OK; });
	Mark(Event::PaintEnd);
	EndPaint();
	return true;
}
}
