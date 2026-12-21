// Local frame worker. Only the parent controller can request
// a frame or an in-memory rewind; it cannot supply a serialized state.
#include "unzip.h"
extern long long rbWait;
long long rbPresentQpc=0;
extern unsigned rbWrites,rbEmpty,rbErrors,rbHash;
namespace RollLab {
static const bool enabled=GetEnvironmentVariableA("RB_LAB",NULL,0)!=0;
static long long qpc(){ LARGE_INTEGER t;QueryPerformanceCounter(&t);return t.QuadPart; }
static long long pace=0;
static bool started=false, done=false;
struct Snapshot { std::vector<UINT8> data; int frame=-1; };
static Snapshot slots[10], *slot;
static size_t pos;
static bool writing, bad;
static unsigned count;
static FILE *layout;
static INT32 scan(BurnArea* a) {
    size_t end=pos+a->nLen;
    if (end>4194304 || (writing && end>slot->data.size())) { bad=true; return 1; }
    if (layout) fprintf(layout,"%zu %u %s\n",pos,a->nLen,a->szName?a->szName:"?");
    if (writing) memcpy(a->Data,slot->data.data()+pos,a->nLen);
    else {
        if (slot->data.size()<end) slot->data.resize(end);
        memcpy(slot->data.data()+pos,a->Data,a->nLen);
    }
    pos=end; count++; return 0;
}
static bool state(int frame,bool load) {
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
    if (strlen(key)!=32 || strcmp(BurnDrvGetTextA(DRV_NAME),"hsf2j") || nBurnBpp!=4 || nBurnSoundLen<=0) { PostQuitMessage(2); return true; }
    static HANDLE map=OpenFileMappingA(FILE_MAP_WRITE,FALSE,key);
    static UINT32* io=map?(UINT32*)MapViewOfFile(map,FILE_MAP_WRITE,0,0,4096+384*224*4):NULL;
    strcat(key,"Q"); static HANDLE q=OpenEventA(SYNCHRONIZE,FALSE,key);
    key[32]='A'; static HANDLE a=OpenEventA(EVENT_MODIFY_STATE,FALSE,key);
    auto draw=pBurnDraw; auto sound=pBurnSoundOut; int pitch=nBurnPitch; static int ra=bRunAhead;
    bRunAhead=0;
    static std::vector<UINT8> image(384*224*4);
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
    io[10]=nBurnCPUSpeedAdjust;
    io[11]=nBurnSoundRate;
    unsigned dips=0;
    for(int i=0;!BurnDrvGetInputInfo(&bi,i);i++)
        if(bi.nType==BIT_DIPSWITCH && bi.pVal) dips=crc32(dips,bi.pVal,1);
    io[12]=dips;
    }
    if(ok){
        long long* stamp=(long long*)(io+24);
        stamp[0]=qpc();
        InputMake(true);
        stamp[1]=qpc();
        stamp[2]=rbWait; rbWait=0;
        stamp[3]=pace; pace=0;
        io[13]=0;
        for(int j=0;j<24;j++) if(*buttons[j]) io[13]|=1u<<j;
        for(int i=0;!BurnDrvGetInputInfo(&bi,i);i++)
            if(bi.nType==BIT_DIGITAL && bi.pVal) *bi.pVal=0;
    }
    while(ok) {
        io[16]=rbWrites;io[17]=rbEmpty;io[18]=rbErrors;io[19]=rbHash;
        io[3]=f; io[4]=crc32(0,slot->data.data(),pos); io[5]=pos;
        io[8]=nBurnSoundLen; io[9]=nBurnFPS;
        if(!SetEvent(a)) break;
        DWORD wait;
        while((wait=MsgWaitForMultipleObjects(1,&q,FALSE,30000,QS_PAINT))==WAIT_OBJECT_0+1){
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
            if(v>(unsigned)f || f-(int)v>8 || !state(v,true)) break;
            f=v; nCurrentFrame=f; continue;
        }
        if((op!=1 && op!=6) || v>=1<<24 || f>=1000000) break;
        for(int j=0;j<24;j++) *buttons[j]=(v>>j)&1;
        long long* metric=(long long*)(io+24);
        metric[4]=qpc();
        nCurrentFrame=++f;
        if(op==6) {
            if(!sound || !pVidImage || nVidImagePitch!=384*4) break;
            pBurnSoundOut=sound; memset(sound,0,pcm.size()*2);
            if(VidFrame()) break;
            metric[5]=qpc();
            if(!state(f,false)) break;
            io[6]=crc32(0,(UINT8*)sound,pcm.size()*2);
            if(hold){
                memcpy(audio[f%10].data(),sound,pcm.size()*2);
                if(f<=hold) memset(sound,0,pcm.size()*2);
                else memcpy(sound,audio[(f-hold)%10].data(),pcm.size()*2);
            }
            io[20]=crc32(0,(UINT8*)sound,pcm.size()*2);
            io[7]=crc32(0,pVidImage,image.size());
            metric[6]=qpc();
            rbPresentQpc=0;
            if(VidPaint(0)) {io[14]++; break;}
            metric[7]=qpc();
            metric[8]=rbPresentQpc;
            // A one-shot phase correction on the NEXT deadline, before polling.
            if(nPaceNext && io[21] && io[21]<=4000)
                nPaceNext+=qpcPaceFreq.QuadPart*io[21]/1000000;
            io[21]=0;
            io[15]++;
            return true;
        }
        nBurnPitch=384*4; pBurnDraw=io[2]?NULL:image.data();
        memset(pcm.data(),0,pcm.size()*2); pBurnSoundOut=pcm.data();
        if(BurnDrvFrame() || !state(f,false)) break;
        if(hold) memcpy(audio[f%10].data(),pcm.data(),pcm.size()*2);
        io[6]=crc32(0,(UINT8*)pcm.data(),pcm.size()*2);
        io[7]=pBurnDraw?crc32(0,image.data(),image.size()):0;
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