// Three independent hardware streams, combined in original byte order.
// Same zero seed, no final XOR. Validate against sequential CRC in the replay suite.
__attribute__((target("sse4.2")))
static unsigned striped(const UINT8 *p,size_t n){
    constexpr unsigned block=32768;
    static unsigned shift[4][256];
    static bool ready=false;
    if(!ready){
        for(int i=0;i<32;i++){
            unsigned long long x=1u<<i;
            for(unsigned j=0;j<block;j+=8)x=__builtin_ia32_crc32di(x,0);
            for(int v=0;v<256;v++)if(v&(1<<(i%8)))shift[i/8][v]^=(unsigned)x;
        }
        ready=true;
    }
    auto advance=[](unsigned v){return shift[0][v&255]^shift[1][(v>>8)&255]^shift[2][(v>>16)&255]^shift[3][v>>24];};
    unsigned long long a=0;
    while(n>=3*block){
        unsigned long long b=0,c=0;
        for(unsigned j=0;j<block;j+=8){
            unsigned long long x,y,z;
            memcpy(&x,p+j,8);memcpy(&y,p+j+block,8);memcpy(&z,p+j+2*block,8);
            a=__builtin_ia32_crc32di(a,x);
            b=__builtin_ia32_crc32di(b,y);
            c=__builtin_ia32_crc32di(c,z);
        }
        a=advance(advance((unsigned)a)^(unsigned)b)^(unsigned)c;
        n-=3*block;p+=3*block;
    }
    while(n--)a=__builtin_ia32_crc32qi(a,*p++);
    return (unsigned)a;
}
