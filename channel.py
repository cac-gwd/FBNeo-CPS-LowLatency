"""Bounded authenticated input channel. Only the caller may touch the game."""
import math, ctypes as c, select, threading, queue, time, struct, hmac, heapq, socket, statistics
from sim import Link
from net import PACK, tag, parse, SESSION_FRAMES
from engine import pct
from collections import defaultdict, deque

freq=c.c_int64()
c.windll.kernel32.QueryPerformanceFrequency(c.byref(freq))
HZ=freq.value
def clock():
    t=c.c_int64()
    c.windll.kernel32.QueryPerformanceCounter(c.byref(t))
    return t.value/HZ
# local timing metadata is never sent to other machines
HEAD=struct.Struct('!Iid')
PROBE=struct.Struct('!cd')
class Channel:
    def __init__(self,s,key,role,n,cfg):
        self.s=s;self.key=key;self.side=role;self.n=n
        self.kind=cfg.get('io','event')
        self.local=s.getpeername()[0].startswith('127.') or s.getpeername()[0]=='::1'
        self.sim=Link(cfg if self.local else {},role)
        self.stop=threading.Event();self.inbox=queue.Queue(128)
        self.rx=None;self.error=None;self.seq=0;self.high=-1;self.bits=0
        self.metrics=defaultdict(lambda:deque(maxlen=SESSION_FRAMES))
        self.ping=[];self.outstanding={};self.unique=0;self.log=[];self.trace=cfg.get('trace',False)
        self.sent={};self.received={};self.first_deliveries={}
        self.start=clock();self.lastping=0
        self.limit=self.start;self.tokens=256
        self.sim.delays=deque(maxlen=1024)
    def __enter__(self):
        if self.kind!='frame':
            self.rx=threading.Thread(target=self.loop,daemon=True)
            self.rx.start()
        return self
    def __exit__(self,*args):
        self.stop.set()
        if self.rx:self.rx.join(1)
    def mark(self,name,value):
        self.metrics[name].append(value)
    def logevent(self,i,name,t):
        if self.trace and len(self.log)<80000:self.log.append((i,name,round((t-self.start)*1000,4)))
    def send(self,payload,frame,got):
        now=clock()
        if now-self.lastping>=.25:
            self.lastping=now
            stamp=now-self.start
            self.outstanding={k:v for k,v in self.outstanding.items() if now-v<5}
            self.outstanding[stamp]=now
            self.probe(b'P',stamp)
            if self.local:self.probe(b'U',now)
        self.seq+=1
        d=tag(self.key,HEAD.pack(self.seq,got,now if self.local else 0)+payload)
        self.s.send(d)
        t=clock();self.logevent(frame,'send',t);self.mark('send_ms',(t-now)*1000)
        self.sent.setdefault(frame,now)
    def probe(self,k,t):
        self.s.send(tag(self.key,PROBE.pack(k,t)))
    def loop(self):
        try:
            while not self.stop.is_set():
                due=self.sim.heap[0][0] if self.sim.heap else clock()+.025
                timeout=max(0,min(.025,due-clock()))
                ready=select.select([self.s],[],[],timeout)[0]
                self.pump(bool(ready))
        except Exception as ex:self.error=ex
    def enqueue(self,item):
        try:self.inbox.put_nowait(item)
        except queue.Full:raise TimeoutError('receive backlog')
    def pump(self,ready=True):
        for _ in range(48 if ready else 0):
            noticed=clock()
            try:d=self.s.recv(256)
            except BlockingIOError:break
            except OSError as ex:
                if getattr(ex,'winerror',0)==10040:continue
                raise
            t=clock()
            self.tokens=min(256,self.tokens+(t-self.limit)*512);self.limit=t
            if self.tokens<1:continue
            self.tokens-=1
            if len(d) not in (35,41,70,HEAD.size+PACK.size+32) or not hmac.compare_digest(tag(self.key,d[:-32]),d):continue
            if len(d)==35 and d.startswith(b'bye') or len(d)==70 and d.startswith(b'finish'):
                self.enqueue((d,None));continue
            if not self.local and len(d)==41 and d[:1] not in (b'P',b'R'):continue
            if len(d)==41 and d[:1] in (b'U',b'V') and self.local:
                self.respond(d,t);continue
            if len(d)==41:
                if d[:1] not in (b'P',b'R',b'A'):continue
                f=-1
            elif len(d)==HEAD.size+PACK.size+32:
                seq,got,tx=HEAD.unpack_from(d)
                if not 1<=seq<=10000000 or not -1<=got<self.n:continue
                if seq>self.high:
                    self.bits=(self.bits<<min(128,seq-self.high))&((1<<128)-1)
                    self.high=seq
                gap=self.high-seq
                if gap>=128 or self.bits&(1<<gap):continue
                self.bits|=1<<gap;self.unique+=1
                f=struct.unpack_from('!I',d,HEAD.size+6)[0]
                if f>=self.n:continue
                self.logevent(f,'readable_observed',noticed);self.logevent(f,'recv',t)
                if self.local:
                    if not math.isfinite(tx) or abs(t-tx)>10:continue
                    self.mark('send_to_read_ms',(t-tx)*1000)
                    if f in (0,1,2,5,10,30,60,120,300,600) and math.isfinite(tx):
                        self.first_deliveries.setdefault(f,tx)
            else:continue
            self.sim.push(t,(d,f))
        while self.sim.heap and self.sim.heap[0][0]<=clock():
            due,_,arrived,_=self.sim.heap[0];t=clock()
            d,f=self.sim.pop(t)
            if f<0:self.respond(d,t);continue
            self.logevent(f,'due',due);self.logevent(f,'released',t)
            self.mark('deadline_late_ms',1000*(t-due))
            seq,got,tx=HEAD.unpack_from(d)
            self.enqueue((tag(self.key,d[HEAD.size:-32]),(t,got,tx)))
    def respond(self,d,t):
        k,x=PROBE.unpack(d[:-32])
        if k in (b'P',b'U'):
            self.probe(b'R' if k==b'P' else b'V',x)
            self.logevent(-1,'reply_'+k.decode(),clock())
        else:
            if k==b'R':
                x=self.outstanding.pop(x,None)
                if x is None:return
            if not math.isfinite(x) or not 0<=t-x<=5:return
            ms=(t-x)*1000
            self.mark({b'V':'raw_rtt_ms',b'R':'sim_rtt_ms',b'A':'game_ack_ms'}[k],ms)
            if k==b'R':self.ping.append(ms)
            self.logevent(-1,'received_'+k.decode(),t)
    def drain(self):
        if self.kind=='frame':self.pump()
        if self.error:raise self.error
        for _ in range(128):
            try:yield self.inbox.get_nowait()
            except queue.Empty:break
    def use(self,index,t):
        tx=self.received.pop(index,None)
        if self.local and tx is not None:
            self.mark('remote_send_to_use_ms',(t-tx)*1000)
            self.logevent(index,'use',t)
            if index%30==15:self.probe(b'A',tx)
    def report(self):
        return {k:pct(list(v)) for k,v in list(self.metrics.items())}
    def phase(self):
        return {str(k):round((self.sent[k]-v)*1000,3) for k,v in list(self.first_deliveries.items()) if k in self.sent}
