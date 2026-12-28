// Optional, bounded capture. No file I/O between the first poll and the final Present.
namespace DisplayProbe {
struct Row {
    int frame, target, depth, jab, rewind, focused;
    long long pace0,pace1,audioWait,input,inputEnd,rb0,rb1,use,normalEnd,raStart,raEnd,ready,submit,present,returned;
    unsigned count,observed; long long sync;
    int result;
};
static const bool enabled=GetEnvironmentVariableA("RA_DISPLAY_TRACE",NULL,0)!=0;
static int rate=0;
static Row current={};
static std::vector<Row> rows;
static char config[512]={};
static long long now(){ LARGE_INTEGER t;QueryPerformanceCounter(&t);return t.QuadPart; }
static void begin(){
    if(rows.empty())rows.reserve(36000);
    current={};current.pace0=now();
}
static void end(int frame,int depth){
    rate=nBurnSoundRate; current.frame=frame;current.depth=depth;
    if(rows.size()<36000)rows.push_back(current);
}
static int jab(){
    BurnInputInfo bi={};
    for(int i=0;!BurnDrvGetInputInfo(&bi,i);i++)
        if(bi.szInfo && bi.pVal && !strcmp(bi.szInfo,"p1 fire 1"))return *bi.pVal!=0;
    return -1;
}
}
void DisplayProbeWrite(){
    using namespace DisplayProbe;
    if(rows.empty())return;
    LARGE_INTEGER freq; QueryPerformanceFrequency(&freq);
    FILE *f=fopen("display.csv","wb");
    if(!f)return;
    fprintf(f,"frame,target,depth,jab,rewind,focus,pace0,pace1,audioWait,input,inputEnd,rb0,rb1,use,normalEnd,raStart,raEnd,ready,submit,present,returned,count,observed,sync,result\n");
    for(auto &r:rows)
        fprintf(f,"%d,%d,%d,%d,%d,%d,%lld,%lld,%lld,%lld,%lld,%lld,%lld,%lld,%lld,%lld,%lld,%lld,%lld,%lld,%lld,%u,%u,%lld,%d\n",
            r.frame,r.target,r.depth,r.jab,r.rewind,r.focused,r.pace0,r.pace1,r.audioWait,r.input,r.inputEnd,r.rb0,r.rb1,r.use,r.normalEnd,r.raStart,r.raEnd,r.ready,r.submit,r.present,r.returned,r.count,r.observed,r.sync,r.result);
    fclose(f);
    f=fopen("display.txt","w");
    if(!f)return;
    extern unsigned rbWrites,rbEmpty,rbErrors;
    fprintf(f,"hz=%lld pid=%lu fps100=%d sampleRate=%d samples=%d inputDriver=%d audioWrites=%u audioEmpty=%u audioErrors=%u %s\n",
        freq.QuadPart,GetCurrentProcessId(),nBurnFPS,rate,nBurnSoundLen,nInputSelect,rbWrites,rbEmpty,rbErrors,config);
    fclose(f);
}
bool DisplayProbeActive(){return DisplayProbe::enabled;}
char *DisplayProbeConfig(){return DisplayProbe::config;}
void DisplayProbeSubmit(){ DisplayProbe::current.submit=DisplayProbe::now(); }
void DisplayProbeResult(long long p,long long e,int hr,unsigned count,unsigned observed,long long sync,bool focused){
    auto &r=DisplayProbe::current;
    r.present=p;r.returned=e;r.result=hr;r.count=count;r.observed=observed;r.sync=sync;r.focused=focused;
}
