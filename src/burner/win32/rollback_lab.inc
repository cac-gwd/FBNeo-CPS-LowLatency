// Local frame worker. Only the parent controller can request
// a frame or an in-memory rewind; it cannot supply a serialized state.
#include "unzip.h"
extern long long rbWait;
long long rbPresentQpc=0;
extern unsigned rbWrites,rbEmpty,rbErrors,rbHash;
extern UINT8* RollbackNativeImage();
unsigned rbMoves=0;
#include "cps3_watch.inc"
namespace RollLab {
// Frame consistency check (not authentication). CPS3 includes 8 MiB of
// character DMA. Use a streaming checksum, identical on pre-SSE4.2 hosts.
__attribute__((target("sse4.2")))
static unsigned fastCrc(const UINT8* p,size_t n) {
    unsigned long long crc=0;
    while(n>=8) {
        unsigned long long word;
        memcpy(&word,p,8);
        crc=__builtin_ia32_crc32di(crc,word);
        p+=8;n-=8;
    }
    while(n--)crc=__builtin_ia32_crc32qi(crc,*p++);
    return (unsigned)crc;
}
#include "cps3_crc.inc"
static unsigned checksum(const UINT8* p,size_t n) {
    if(n<4194304)return crc32(0,p,n);
    if(__builtin_cpu_supports("sse4.2"))return C3Watch::lanes?striped(p,n):fastCrc(p,n);
    static unsigned table[256]={};
    if(!table[1])for(unsigned i=0;i<256;i++){
        unsigned v=i;
        for(int k=0;k<8;k++)v=(v>>1)^((v&1)?0x82f63b78u:0);
        table[i]=v;
    }
    unsigned v=0;
    while(n--)v=(v>>8)^table[(v^*p++)&255];
    return v;
}
static const bool enabled=GetEnvironmentVariableA("RB_LAB",NULL,0)!=0;
static long long qpc(){ LARGE_INTEGER t;QueryPerformanceCounter(&t);return t.QuadPart; }
static long long pace=0;
static bool started=false, done=false;
struct Snapshot { std::vector<UINT8> data; int frame=-1; unsigned versions[C3Watch::Pages]={}; };
static Snapshot slots[10], *slot;
static size_t pos;
static bool writing, bad, checking;
static unsigned count;
static FILE *layout;
static INT32 scan(BurnArea* a) {
    size_t end=pos+a->nLen;
    if (end>32*1024*1024 || ((writing || checking) && end>slot->data.size())) { bad=true; return 1; }
    if (layout) fprintf(layout,"%zu %u %s\n",pos,a->nLen,a->szName?a->szName:"?");
    if (checking) {
        if (memcmp(a->Data,slot->data.data()+pos,a->nLen)) bad=true;
    } else if(C3Watch::active && a->Data==C3Watch::chars && a->nLen==C3Watch::Bytes){
        if(slot->data.size()<end)slot->data.resize(end);
        C3Watch::transfer(slot->data.data()+pos,slot->versions,writing);
    } else if (writing) C3Watch::copyArea(a->Data,slot->data.data()+pos,a->nLen,true);
    else {
        if (slot->data.size()<end) slot->data.resize(end);
        C3Watch::copyArea(slot->data.data()+pos,a->Data,a->nLen,false);
    }
    pos=end; count++; return 0;
}
static bool state(int frame,bool load) {
    C3Watch::atFrame=frame;
    slot=&slots[frame%10];
    if (load && slot->frame!=frame) return false;
    auto old=BurnAcb; BurnAcb=scan; pos=count=0; writing=load; bad=false;
    int rc=BurnAreaScan(ACB_FULLSCAN|ACB_RUNAHEAD|(load?ACB_WRITE:ACB_READ),NULL);
    BurnAcb=old; slot->frame=frame;
    return !rc && !bad && pos && pos==slot->data.size();
}
static bool run() {
    if(done) return false;
    char key[48]={};
    if (!GetEnvironmentVariableA("RB_LAB",key,sizeof(key))) return false;
    char requested[16]={};
    GetEnvironmentVariableA("RB_GAME", requested, sizeof(requested));
    const char* allowed[]={"hsf2j","ssf2xj","sfz3j","sfiii3nr1","vsavj","sf2hfj","sf2j","sf2cejc","ssf2j","sfzj","sfz2j","vampj","vhuntj","vsav2","vhunt2","sfiiij","sfiii2j"};
    bool match=false;
    for(auto id:allowed) if(!strcmp(id,requested) && !strcmp(id,BurnDrvGetTextA(DRV_NAME))) match=true;
    int width=0,height=0;
    BurnDrvGetVisibleSize(&width,&height);
    if (strlen(key)!=32 || !match || width!=384 || height!=224 || (nBurnBpp!=4 && nBurnBpp!=2) || nBurnSoundLen<=0) { PostQuitMessage(2); return true; }
    static HANDLE map=OpenFileMappingA(FILE_MAP_WRITE,FALSE,key);
    static UINT32* io=map?(UINT32*)MapViewOfFile(map,FILE_MAP_WRITE,0,0,4096+384*224*4):NULL;
    strcat(key,"Q"); static HANDLE q=OpenEventA(SYNCHRONIZE,FALSE,key);
    key[32]='A'; static HANDLE a=OpenEventA(EVENT_MODIFY_STATE,FALSE,key);
    auto draw=pBurnDraw; auto sound=pBurnSoundOut; int pitch=nBurnPitch; static int ra=bRunAhead;
    bRunAhead=0;
    static std::vector<UINT8> image(384*224*nBurnBpp);
    static std::vector<INT16> preview(nBurnSoundLen*2);
    static std::vector<INT16> pcm(nBurnSoundLen*2);
    const char* actions[]={"coin","start","up","down","left","right","fire 1","fire 2","fire 3","fire 4","fire 5","fire 6"};
    UINT8* buttons[24]={}; int found=0;
    BurnInputInfo bi={};
    for(int i=0;!BurnDrvGetInputInfo(&bi,i);i++) {
        if(!bi.szInfo || !bi.pVal) continue;
        for(int j=0;j<24;j++) {
            char n[32]; sprintf(n,"p%d %s",1+j/12,actions[j%12]);
            if(!strcmp(n,bi.szInfo)){buttons[j]=bi.pVal; found++;}
        }
    }
    static std::vector<INT16> audio[10];
    static int hold=0;
    static int f=0;
    int rc=3;
    bool ok=io && q && a && found==24;
    static Snapshot boot;
    static bool staged=false;
    static unsigned stagedCrc=0;
    static long long stagedTime=0;
    // Test-only telemetry. No network fields and no change of scan length.
    static const bool profile=GetEnvironmentVariableA("RB_MEASURE_STATE",NULL,0)!=0;
    if(!ok) { bRunAhead=ra; PostQuitMessage(3); return true; }
    if(!started){
    started=true;
    char option[2]={};
    if(GetEnvironmentVariableA("RB_HOLD",option,2)==1 && option[0]>='0' && option[0]<='3')hold=option[0]-'0';
    for(auto &v:audio)v.resize(pcm.size());
    layout=fopen("layout.txt","w");
    ok=ok && state(0,false);
    if(layout) fclose(layout);
    layout=NULL;
    boot=slots[0];
    if(ok && pos>=4194304) for(auto &s:slots) s.data.resize(pos);
    io[10]=nBurnCPUSpeedAdjust;
    io[11]=nBurnSoundRate;
    unsigned dips=0;
    for(int i=0;!BurnDrvGetInputInfo(&bi,i);i++)
        if(bi.nType==BIT_DIPSWITCH && bi.pVal) dips=crc32(dips,bi.pVal,1);
    io[12]=dips;
    BurnRomInfo rom={};
    for(int i=0;!BurnDrvGetRomInfo(&rom,i);i++) {
        if(!rom.nLen || (rom.nType & (BRF_OPT|BRF_NODUMP))) continue;
        if(io[50]>=240) {ok=false;break;}
        unsigned at=52+2*io[50]++;
        io[at]=rom.nLen; io[at+1]=rom.nCrc;
    }
    }
    if(ok){
        long long* stamp=(long long*)(io+24);
        stamp[0]=qpc();
        InputMake(true);
        stamp[1]=qpc();
        if(DisplayProbe::enabled){auto &r=DisplayProbe::current;r.input=stamp[0];r.inputEnd=stamp[1];r.audioWait=rbWait;}
        stamp[2]=rbWait; rbWait=0;
        stamp[3]=pace; pace=0;
        io[13]=0;
        for(int j=0;j<24;j++) if(*buttons[j]) io[13]|=1u<<j;
        for(int i=0;!BurnDrvGetInputInfo(&bi,i);i++)
            if(bi.nType==BIT_DIGITAL && bi.pVal) *bi.pVal=0;
    }
    while(ok) {
        io[16]=rbWrites;io[17]=rbEmpty;io[18]=rbErrors;io[19]=rbHash;
        io[48]=rbMoves; io[49]=nBurnBpp;
        auto hashStart=profile?qpc():0;
        io[3]=f; io[4]=staged?stagedCrc:checksum(slot->data.data(),pos); io[5]=pos;
        if(profile) *((long long*)(io+556))=staged?stagedTime:qpc()-hashStart;
        staged=false;
        io[8]=nBurnSoundLen; io[9]=nBurnFPS;
        io[640]=C3Watch::active;io[641]=C3Watch::failure;io[642]=C3Watch::failureFrame;
        io[643]=pos<4194304?0:!__builtin_cpu_supports("sse4.2")?1:C3Watch::lanes?3:2;
        io[644]=(unsigned)C3Watch::stats[0];
        if(profile)memcpy(io+600,C3Watch::stats,sizeof(C3Watch::stats));
        if(!SetEvent(a)) break;
        DWORD wait;
        while((wait=MsgWaitForMultipleObjects(1,&q,FALSE,30000,QS_PAINT|QS_SENDMESSAGE))==WAIT_OBJECT_0+1){
            MSG msg;
            while(PeekMessage(&msg,NULL,WM_PAINT,WM_PAINT,PM_REMOVE)) DispatchMessage(&msg);
        }
        if(wait!=WAIT_OBJECT_0) break;
        unsigned op=io[0],v=io[1];
        if(!op){rc=0;break;}
        if(op==3) break;
        if(op==4){
            slots[0]=boot;
            if(!state(0,true)) break;
            f=nCurrentFrame=io[6]=io[7]=0; continue;
        }
        if(op==5){memcpy(io+1024,image.data(),image.size());continue;}
        if(op==2){
            if(DisplayProbe::enabled){auto &r=DisplayProbe::current;if(!r.rb0)r.rb0=qpc();r.rewind+=int(f)-int(v);}
            if(v>(unsigned)f || f-(int)v>8 || !state(v,true)) break;
            f=v; nCurrentFrame=f; continue;
        }
        if((op!=1 && op!=6 && op!=7) || v>=1<<24 || f>=1000000) break;
        for(int j=0;j<24;j++) *buttons[j]=(v>>j)&1;
        long long* metric=(long long*)(io+24);
        metric[4]=qpc();
        nCurrentFrame=++f;
        // 6 = paced presentation, 7 = lab rendering without pacing.
        // 1 = historical replay. Never speculate in that path.
        unsigned depth=op==1 ? 0 : io[540];
        if(depth>2 || (depth && (io[541]>=1u<<24 || io[542]>=1u<<24))) break;
        long long *timing=(long long*)(io+548);
        io[543]=depth;
        timing[0]=timing[1]=timing[2]=timing[3]=0;
        if(op==6 || op==7) {
            bool display=op==6;
            if(display && (!sound || !pVidImage || nVidImagePitch!=384*4)) break;
            auto out=display ? sound : pcm.data();
            pBurnSoundOut=out; memset(out,0,pcm.size()*2);
            // The authoritative frame always renders and produces audio.
            if(!depth && display) {
                if(VidFrame()) break;
            } else {
                nBurnPitch=384*nBurnBpp; pBurnDraw=image.data();
                if(BurnDrvFrame()) break;
            }
            metric[5]=qpc();
            if(display && DisplayProbe::enabled){auto &r=DisplayProbe::current;r.jab=(v>>6)&1;r.use=metric[4];r.normalEnd=metric[5];}
            if(!state(f,false)) break;
            timing[0]=qpc()-metric[5];
            io[6]=crc32(0,(UINT8*)out,pcm.size()*2);
            auto canonical=(!depth && display) ? RollbackNativeImage() : image.data();
            if(!canonical)break;
            io[7]=crc32(0,canonical,image.size());
            io[544]=io[7]; io[545]=f+depth;
            if(depth) {
                // Only the last speculative frame goes to the display.
                // Do not advance f or save to any of the ten history slots.
                auto t=qpc();
                auto oldFlag=bBurnRunAheadFrame;
                bBurnRunAheadFrame=1;
                for(unsigned step=1;step<=depth;step++) {
                    nCurrentFrame=f+step;
                    unsigned mask=io[540+step];
                    for(int j=0;j<24;j++) *buttons[j]=(mask>>j)&1;
                    pBurnSoundOut=preview.data();
                    memset(pBurnSoundOut,0,preview.size()*2);
                    if(display && step==depth) {
                        if(DisplayProbe::enabled)DisplayProbe::current.target=nCurrentFrame;
                        if(VidFrame()) {ok=false;break;}
                    } else {
                        nBurnPitch=384*nBurnBpp; pBurnDraw=image.data();
                        if(BurnDrvFrame()) {ok=false;break;}
                    }
                }
                bBurnRunAheadFrame=oldFlag;
                nCurrentFrame=f;
                pBurnSoundOut=out; pBurnDraw=draw; nBurnPitch=pitch;
                for(int j=0;j<24;j++) *buttons[j]=(v>>j)&1;
                auto end=qpc();
                timing[1]=end-t;
                if(display && DisplayProbe::enabled){DisplayProbe::current.raStart=t;DisplayProbe::current.raEnd=end;}
                if(!state(f,true) || !ok)break;
                timing[2]=qpc()-end;
                if(io[546]) {
                    // Read back through the scanner without changing the saved bytes.
                    checking=true;
                    bool verified=state(f,false);
                    checking=false;
                    if(!verified){io[547]++;break;}
                    timing[3]=qpc()-end-timing[2];
                }
                auto future=display ? RollbackNativeImage() : image.data();
                if(!future)break;
                io[544]=crc32(0,future,image.size());
            }
            if(!display)continue;
            if(hold){
                memcpy(audio[f%10].data(),sound,pcm.size()*2);
                if(f<=hold) memset(sound,0,pcm.size()*2);
                else memcpy(sound,audio[(f-hold)%10].data(),pcm.size()*2);
            }
            io[20]=crc32(0,(UINT8*)sound,pcm.size()*2);
            metric[6]=qpc();
            if(DisplayProbe::enabled) DisplayProbe::current.ready=metric[6];
            rbPresentQpc=0;
            if(VidPaint(0)) {io[14]++; break;}
            metric[7]=qpc();
            metric[8]=rbPresentQpc;
            if(DisplayProbe::enabled)DisplayProbe::end(f,depth);
            // A one-shot phase correction on the NEXT deadline, before polling.
            if(nPaceNext && io[21] && io[21]<=4000)
                nPaceNext+=qpcPaceFreq.QuadPart*io[21]/1000000;
            io[21]=0;
            io[15]++;
            // Full snapshot is immutable until the next command. Finish this
            // checksum before the next paced wait and physical input poll.
            if(pos>=4194304){
                auto t=profile?qpc():0;
                stagedCrc=checksum(slot->data.data(),pos);
                if(profile) stagedTime=qpc()-t;
                staged=true;
            }
            return true;
        }
        nBurnPitch=384*nBurnBpp; pBurnDraw=io[2]?NULL:image.data();
        memset(pcm.data(),0,pcm.size()*2); pBurnSoundOut=pcm.data();
        if(BurnDrvFrame() || !state(f,false)) break;
        if(hold) memcpy(audio[f%10].data(),pcm.data(),pcm.size()*2);
        io[6]=crc32(0,(UINT8*)pcm.data(),pcm.size()*2);
        io[7]=pBurnDraw?crc32(0,image.data(),image.size()):0;
        if(DisplayProbe::enabled && DisplayProbe::current.rb0) DisplayProbe::current.rb1=qpc();
    }
    pBurnDraw=draw; pBurnSoundOut=sound; nBurnPitch=pitch; bRunAhead=ra;
    if(io) UnmapViewOfFile(io);
    if(map) CloseHandle(map);
    if(q) CloseHandle(q);
    if(a) CloseHandle(a);
    done=true;
    PostQuitMessage(rc); return true;
}
}
