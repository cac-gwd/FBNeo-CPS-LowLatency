#pragma once

// The standalone Windows run loop owns the recorder. Hooks run on that thread.
namespace LatencyTrace {
using Tick = long long;
enum class Event {
	Frame, Outcome, VideoConfig, AudioConfig, RunConfig,
	InputStart, InputEnd, DeviceSample, DeviceChange,
	EmulationStart, EmulationEnd, CpsPorts, CpsPortChange, CpsRead,
	CpsDrawStart, CpsDrawEnd, VideoFrameStart, VideoFrameEnd,
	UploadStart, UploadEnd, GpuDrawStart, GpuDrawEnd,
	PaintStart, PaintEnd, PresentStart, PresentEnd,
	PaceWait, DwmWait, AudioWait, AudioBuffer,
	DxgiConfig, BackendWait, ProbeConfig, ImageProbe,
	PaceEnd, InputMapStart, InputMapEnd, DevicePollStart, DevicePollEnd,
	D3d11Output, D3d11Surface, RunAhead, CpsObjectLatch, CpsObjectDraw, CpsMemory
};
enum class Output { Dxgi = 1, D3d9, DirectDrawFlip, DirectDrawBlt };
enum class Device { XInput = 1, DirectInput, DirectInputKeyboard };
enum class FrameOutcome { Ready, Skipped, VideoFailed, Unpresented };
struct Stamp { unsigned id, emu; };

extern bool enabled;
extern bool probeEnabled;
extern Stamp current;
bool Start();
bool Stop();
bool SelfTest();
Tick Clock();
void Add(Event event, int a = 0, int b = 0, int c = 0);
void MarkAt(Tick tick, Event event, int a = 0, int b = 0, int c = 0);
void BeginFrame(unsigned emu, const char* game);
void EndFrame(FrameOutcome outcome, bool paintAttempted = false);
void BeginPaint();
void EndPaint();
void Invalidate();
void Pad(Device device, unsigned slot, unsigned buttons, Tick acquired = 0);
void Ports(unsigned packed);
bool FirstRead(unsigned slot);
void Probe(const unsigned char* pixels, int pitch, int bpp, int width, int height);
void AudioState(int backend, int used, int capacity);
void AudioWaited(Tick start);
void Waited(Event event, Tick start, Tick end = 0);

inline bool Recording() { return current.id != 0; }
inline int HashBytes(const unsigned char* data, int size)
{
	unsigned hash = 2166136261u;
	for (int i = 0; i < size; i++) hash = (hash ^ data[i]) * 16777619u;
	return static_cast<int>(hash);
}

inline void Mark(Event event, int a = 0, int b = 0, int c = 0)
{
	if (Recording()) Add(event, a, b, c);
}

inline Tick EndDevicePoll(Device device, unsigned slot, int status)
{
	const Tick end = Recording() ? Clock() : 0;
	if (end) MarkAt(end, Event::DevicePollEnd, static_cast<int>(device), slot, status);
	return end;
}

class Span {
	Event end;
public:
	Span(Event begin, Event endEvent) : end(endEvent) { Mark(begin); }
	~Span() { Mark(end); }
};

template<typename Call>
auto Present(Output output, int sync, int flags, Call call) -> decltype(call())
{
	Mark(Event::PresentStart, static_cast<int>(output), sync, flags);
	const auto result = call();
	Mark(Event::PresentEnd, static_cast<int>(output), result);
	return result;
}
}
