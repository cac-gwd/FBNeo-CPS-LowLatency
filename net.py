"""Authenticated, loopback-only rollback regression. No internet listener."""
from engine import *
import hashlib,hmac,random,socket,multiprocessing as mp,heapq,math,re,zipfile
import procstats as psutil
from collections import deque
# A manual session spans about 30 minutes at the native 59.63 Hz.
SESSION_FRAMES=108_000
PACK=struct.Struct('!4sBBIiI12H')
def identity(w):
    src=(ROOT/'src/burn/drv/capcom/d_cps2.cpp').read_bytes().split(b'Hsf2jRomDesc[] = {')[1].split(b'};')[0]
    wanted=[(int(a,16),int(b,16)) for a,b in re.findall(rb'"\s*,\s*(0x\w+),\s*(0x\w+)',src)]
    if len(wanted)!=16:raise RuntimeError('ROM manifest')
    ids={}
    for name in ['hsf2j.zip','hsf2.zip']:
        with zipfile.ZipFile(Path(os.environ['RB_ROM_DIR'])/name) as z:
            for item in z.infolist():
                k=item.file_size,item.CRC
                if k in wanted:
                    digest=hashlib.sha256(z.read(item)).digest()
                    if ids.setdefault(k,digest)!=digest:raise ValueError('ambiguous ROM')
    h=hashlib.sha256(b'RB01:hsf2j:hs2j.03c:0F')
    for k in wanted:h.update(ids[k])
    for p in ['fbneo64.exe','queue.dll']:h.update((ROOT/p).read_bytes())
    h.update(w.buf[12:52])
    return h.digest()
def tag(key,data):return data+hmac.digest(key,data,'sha256')
def parse(key,data,role,tick,n):
    if len(data)!=PACK.size+32 or not hmac.compare_digest(tag(key,data[:-32]),data):return
    magic,side,version,f,cf,crc,*inputs=PACK.unpack(data[:-32])
    if magic!=b'RBL1' or side!=1-role or version!=1 or not 0<=f<=min(tick,n-1) or f<tick-40:return
    if not -1<=cf<f or any(v>=4096 for v in inputs):return
    return f,cf,crc,inputs
def crc(s):
    import zlib
    return zlib.crc32(struct.pack('!III',*s))
def case(w,role,sock,bar,key,config):
    rtt,delay,loss,jitter,n=config
    if w.cmd(4)!=w.initial:raise ValueError('reset')
    e=Engine(w,role)
    rng=random.Random(4567+role)
    pending=[];recent=deque([0]*12,maxlen=12);claims={};drops=0;stalls=0
    start=time.perf_counter()
    proc=psutil.Process(w.p.pid)
    def cpu():
        t=proc.cpu_times()
        return t.user+t.system
    before=cpu()
    for tick in range(n+24):
        # One virtual link clock for reproducibility. Barrier carries no game data.
        if tick==0 and delay:e.confirm([0]*delay)
        if tick<n:recent.appendleft((controls(tick+1)>>(12*role))&4095)
        cf=min(e.known,e.next,n-1)-1
        payload=PACK.pack(b'RBL1',role,1,min(tick,n-1),cf,crc(e.history[cf]) if cf>=0 else 0,*recent)
        if rng.random()>=loss:
            wait=max(0,rtt/2+rng.uniform(-jitter,jitter))
            due=tick+math.ceil(wait*59.63/1000)
            heapq.heappush(pending,(due,tick,tag(key,payload)))
        else:drops+=1
        while pending and pending[0][0]<=tick:sock.send(heapq.heappop(pending)[2])
        bar.wait(8)
        while True:
            try:data=sock.recv(256)
            except BlockingIOError:break
            except OSError as err:
                if err.winerror==10040:continue
                raise
            result=parse(key,data,role,tick,n)
            if not result:continue
            f,claimed,check,inputs=result
            if claimed>=0:
                if claims.setdefault(claimed,check)!=check:raise ValueError('conflicting claim')
            # Send frame t is used at simulation frame t+delay.
            if f+delay>=e.known:
                if f+delay-e.known>=12:raise TimeoutError('redundancy exhausted')
                e.confirm([inputs[f+delay-j] for j in range(e.known,min(n,f+delay+1))])

        for i in list(claims):
            if i<min(e.known,e.next) and crc(e.history[i])!=claims.pop(i):raise ValueError(('desync',i))
        if e.next<n:
            if e.next-e.known>=8:stalls+=1
            else:
                local=controls(e.next+1-delay) if e.next>=delay else 0
                e.advance((local>>(12*role))&4095)
        bar.wait(8)
    if min(e.next,e.known)!=n:raise TimeoutError('unconfirmed')
    elapsed=time.perf_counter()-start
    # Digest every confirmed frame, including the trailing inputs.
    digest=hashlib.sha256()
    for i in range(n):digest.update(struct.pack('!III',*e.history[i]))
    return dict(role=role,config=config,confirmed=n,digest=digest.hexdigest(),lost=drops,stalls=stalls,
        cpu_core_pct=round(100*(cpu()-before)/elapsed,2),rss_mib=round(proc.memory_info().rss/1048576,2),
        elapsed=round(elapsed,2),**e.stats())
def peer(role,sock,bar,key,cases,results):
 try:
    with Worker() as w:
        hello=tag(key,bytes([role])+identity(w))
        sock.settimeout(35)
        sock.send(hello)
        if not hmac.compare_digest(sock.recv(256),tag(key,bytes([1-role])+hello[1:-32])):raise ValueError('incompatible peer')
        sock.setblocking(False)
        for i,cfg in enumerate(cases):
            bar.wait(12)
            stats=case(w,role,sock,bar,hmac.digest(key,str(i).encode(),'sha256'),cfg)
            results.put(stats)
 except BaseException:
    bar.abort()
    results.put(None)
    raise
def run(cases,path):
    socks=[socket.socket(socket.AF_INET,socket.SOCK_DGRAM) for _ in range(2)]
    for s in socks:s.bind(('127.0.0.1',0))
    for i,s in enumerate(socks):s.connect(socks[1-i].getsockname())
    key=secrets.token_bytes(32)
    bar=mp.Barrier(2);results=mp.Queue()
    procs=[mp.Process(target=peer,args=(i,s,bar,key,cases,results)) for i,s in enumerate(socks)]
    for p in procs:p.start()
    for s in socks:s.close()
    try:
        for cfg in cases:
            pair=[results.get(timeout=90) for _ in procs]
            if not all(pair) or {p['role'] for p in pair}!={0,1} or any(p['config']!=cfg for p in pair) or pair[0]['digest']!=pair[1]['digest']:raise ValueError(('peer failure',cfg,pair))
            print(cfg,[(p['rollbacks'],p['maximum'],p['stalls']) for p in pair],flush=True)
            with open(path,'a') as out:out.write(json.dumps(sorted(pair,key=lambda p:p['role']))+'\n')
    finally:
        for p in procs:p.join(12)
        for p in procs:
            if p.is_alive():p.terminate()
        if any(p.exitcode for p in procs):raise RuntimeError('peer exit')
if __name__=='__main__':
    cases=[(r,d,0,0,2500) for r in (0,20,50,100,150,200) for d in range(4)]
    cases.extend((100,1,l,26,4000) for l in (.01,.03,.05))
    run(cases if 'all' in sys.argv else [(100,1,.03,26,2500)],ROOT/'scratch'/('matrix-%s.jsonl'%time.time_ns()))