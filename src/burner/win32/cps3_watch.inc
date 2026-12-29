// Windows x64 worker. Keep all ten full, independently restorable arrays.
// Track the emulated RAM, not virtual addresses supplied by a peer.
namespace C3Watch {
static const unsigned Page=4096, Pages=2048, Bytes=Page*Pages;
static void *allocation;
static UINT8 *chars;
static bool active, lanes;
static unsigned failure, failureFrame, atFrame;
static unsigned current[Pages], serial;
static unsigned long long stats[16];
static long long now();
static void copyArea(void* dst,const void* src,size_t bytes,bool){memcpy(dst,src,bytes);}
static long long now(){ LARGE_INTEGER t;QueryPerformanceCounter(&t);return t.QuadPart; }
static UINT8 *reserve(size_t n,size_t offset){
    char mode[16]={};
    if(!GetEnvironmentVariableA("RB_LAB",NULL,0) ||
       GetEnvironmentVariableA("CPS3_STATE",mode,sizeof(mode))>=sizeof(mode))return nullptr;
    if(!*mode)strcpy(mode,"fast");

    lanes=!strcmp(mode,"fast") || !strcmp(mode,"parallel");
    if(strcmp(mode,"fast") && strcmp(mode,"watch"))return nullptr;
    SYSTEM_INFO si; GetSystemInfo(&si);
    if(si.dwPageSize!=Page || offset+Bytes>n){failure=1;return nullptr;}
    allocation=VirtualAlloc(NULL,n+Page,MEM_RESERVE|MEM_COMMIT|MEM_WRITE_WATCH,PAGE_READWRITE);
    if(!allocation){failure=2;return nullptr;}
    auto mem=(UINT8*)allocation+((Page-offset%Page)%Page);
    chars=mem+offset;active=true;
    return mem;
}
static void stop(unsigned why=3){
    failure=why;failureFrame=atFrame;
    active=false; ++stats[6]; // all slots contain complete bytes: resume full memcpy
}
static void transfer(UINT8* saved,unsigned *versions,bool load){
    auto start=now();
    void *addresses[Pages]; ULONG_PTR n=Pages; ULONG gran=0;
    if(GetWriteWatch(WRITE_WATCH_FLAG_RESET,chars,Bytes,addresses,&n,&gran) ||
       gran!=Page || n>Pages || ++serial==0)stop();
    if(active){
        for(size_t j=0;j<n;++j){
            size_t off=(uintptr_t)addresses[j]-(uintptr_t)chars;
            if(off>=Bytes || off%Page){stop(4);break;}
            current[off/Page]=serial;
        }
    }
    ++stats[0];stats[1]+=n;stats[2]+=now()-start;
    unsigned copied=0;
    if(active){
        for(unsigned i=0;i<Pages;++i){
            bool different=!current[i] || current[i]!=versions[i];
            if(!different)continue;
            ++copied;
            {
                auto a=chars+i*Page,b=saved+i*Page;
                if(load)memcpy(a,b,Page);else memcpy(b,a,Page);
            }
            if(load)current[i]=versions[i];
            else {
                if(!current[i])current[i]=serial;
                versions[i]=current[i];
            }
        }
    }
    if(!active){
        if(load)copyArea(chars,saved,Bytes,true);else copyArea(saved,chars,Bytes,false);
    }

    // Only the worker thread may mutate emulated RAM, including during rewind.
    if(load && active && copied && ResetWriteWatch(chars,Bytes))stop(5);
    stats[3+load]+=copied;stats[5]+=load;
    stats[9+load]+=now()-start;
}
}
UINT8 *C3Allocate(size_t n,size_t offset){return C3Watch::reserve(n,offset);}
bool C3Release(UINT8 *mem){
    using namespace C3Watch;
    if(!allocation || !mem)return false;
    VirtualFree(allocation,0,MEM_RELEASE);
    allocation=nullptr;chars=nullptr;active=false;
    return true;
}
