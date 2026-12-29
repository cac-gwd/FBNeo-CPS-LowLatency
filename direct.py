"""One authenticated datagram per packet. No external services or address discovery."""
from pathlib import Path
import ctypes as C, secrets, struct, hashlib, threading, socket, select, time
import base64, ipaddress, re, statistics, dataclasses, math
from time import perf_counter as now
from net import SESSION_FRAMES
import games

DLL=Path(__file__).resolve().with_name('rbcrypto.dll')
if hashlib.sha256(DLL.read_bytes()).hexdigest()!='8742ade40a062a2b07092c4a66248eab379354d72808c88c7d344b81494d2f2f':
    raise ImportError('libsodium mismatch')
lib=C.CDLL(str(DLL))
if lib.rb_init()<0:raise ImportError('sodium_init')
for call in (lib.rb_seal,lib.rb_open):
    call.argtypes=[C.c_void_p,C.c_char_p,C.c_ulonglong,C.c_char_p,C.c_char_p]
    call.restype=C.c_int
WIRE=struct.Struct('!16sBI')
TICKET=struct.Struct('!B16sHBBI16s32s12s')
PREFIX='CPS5.A4.'
class Invalid(ValueError):pass

def address(value):
    if not isinstance(value,str) or '%' in value or len(value)>64:raise Invalid('address')
    try:a=ipaddress.ip_address(value)
    except ValueError:raise Invalid('address') from None
    if a.is_unspecified or a.is_multicast or a.is_link_local or getattr(a,'ipv4_mapped',None) or (a.version==4 and (a.is_reserved or int(a)<1<<24 or int(a)&255==255)):
        raise Invalid('address')
    if a.version==6 and not (a.is_loopback or a in ipaddress.IPv6Network('2000::/3') or a in ipaddress.IPv6Network('fc00::/7')):raise Invalid('address')
    return a

def portnum(v):
    if not re.fullmatch('[0-9]{1,5}',str(v)) or not 1024<=int(v)<=65535:raise Invalid('port')
    return int(v)

def endpoint(text,port,family):
    m=re.fullmatch(r'\[([0-9a-fA-F:]+)\](?::([0-9]+))?',text)
    if m:text,port=m[1],m[2] or port
    elif text.count(':')==1:text,port=text.split(':')
    a=address(text)
    if a.version!=family:raise Invalid('family')
    return str(a),portnum(port)

@dataclasses.dataclass(frozen=True,repr=False)
class Ticket:
    ip:str
    port:int
    seat:int
    delay:int
    issued:int=dataclasses.field(default_factory=lambda:int(time.time()))
    sid:bytes=dataclasses.field(default_factory=lambda:secrets.token_bytes(16))
    key:bytes=dataclasses.field(default_factory=lambda:secrets.token_bytes(32))
    game:str='hsf2j'
    def check(self):
        try:games.allowed(self.game)
        except ValueError:raise Invalid('game') from None
        address(self.ip);portnum(self.port)
        if self.seat not in (0,1) or self.delay not in range(4):raise Invalid('options')
        if not -120<=time.time()-self.issued<600:raise Invalid('expired')
        if len(self.sid)!=16 or len(self.key)!=32 or not any(self.key):raise Invalid('invite')
        return self
    def export(self):
        a=address(self.check().ip)
        return PREFIX+base64.urlsafe_b64encode(TICKET.pack(a.version,a.packed,self.port,self.seat,self.delay,self.issued,self.sid,self.key,self.game.encode("ascii"))).decode()
    @classmethod
    def read(cls,text):
        if not isinstance(text,str) or not text.startswith(PREFIX) or len(text)>160:raise Invalid('protocol')
        try:
            ver,raw,port,seat,delay,issued,sid,key,game=TICKET.unpack(base64.b64decode(text[len(PREFIX):],altchars=b'-_',validate=True))
            ip=ipaddress.ip_address(raw[:4] if ver==4 else raw)
        except (ValueError,struct.error):raise Invalid('invite') from None
        obj=cls(str(ip),port,seat,delay,issued,sid,key,game.rstrip(b'\0').decode('ascii','replace')).check()
        if text!=obj.export():raise Invalid('invite')
        return obj

def seal(key,msg):
    nonce=secrets.token_bytes(24)
    out=C.create_string_buffer(len(msg)+16)
    if lib.rb_seal(out,msg,len(msg),nonce,key):raise RuntimeError('secretbox')
    return nonce+out.raw

def unseal(key,d):
    if not 40+WIRE.size+1<=len(d)<=40+WIRE.size+320:return
    out=C.create_string_buffer(len(d)-40)
    if not lib.rb_open(out,d[24:],len(d)-24,d[:24],key):return out.raw

class Envelope:
    def __init__(self,ticket,guest):
        self.t=ticket;self.sender=int(guest);self.tx=0;self.high=0;self.mask=0
        self.lock=threading.Lock()
    def packet(self,body):
        if not 1<=len(body)<=320:raise Invalid('size')
        with self.lock:
            self.tx+=1
            return seal(self.t.key,WIRE.pack(self.t.sid,self.sender,self.tx)+body)
    def accept(self,d):
        m=unseal(self.t.key,d)
        if not m:return
        sid,source,num=WIRE.unpack_from(m)
        if sid!=self.t.sid or source!=1-self.sender or not 1<=num<=10000000:return
        if num>self.high:
            self.mask=(self.mask<<min(128,num-self.high))&((1<<128)-1)
            self.high=num
        gap=self.high-num
        if gap>=128 or self.mask&(1<<gap):return
        self.mask|=1<<gap
        return m[WIRE.size:]

class Pipe:
    def __init__(self,s,t,guest,stop):
        self.sock=s;self.ticket=t;self.box=Envelope(t,guest);self.guest=guest;self.stop=stop
        self.tokens=24;self.last=now();self.game=False;self.context=b''
    def fileno(self):return self.sock.fileno()
    def getpeername(self):return self.sock.getpeername()
    def put(self,data):
        self.sock.send(self.box.packet(data))
    def take(self):
        # Bound work before decryption. Sleep only on the receive path under overload.
        t=now();rate=512 if self.game else 64
        self.tokens=min(rate,self.tokens+(t-self.last)*rate);self.last=t
        if self.tokens<1:
            time.sleep(.003)
            raise BlockingIOError()
        self.tokens-=1
        try:d,src=self.sock.recvfrom(385)
        except OSError as e:
            if getattr(e,'winerror',0)==10040:return None,None
            raise
        if self.getpeer and src[:2]!=self.getpeer[:2]:return None,None
        if not self.getpeer:
            try:address(src[0])
            except Invalid:return None,None
        return self.box.accept(d),src
    getpeer=None
    def poll(self,limit):
        if self.stop():raise InterruptedError()
        if now()>=limit:raise TimeoutError('deadline')
        if select.select([self.sock],[],[],.02)[0]:
            try:return self.take()
            except BlockingIOError:pass
        return None,None
    def link(self,src):
        self.sock.connect(src)
        self.getpeer=self.sock.getpeername()
    def send(self,data):
        self.put(b'D'+self.context+data)
    def recv(self,size):
        msg,_=self.take()
        if not msg:return b''
        if msg==b'S'+self.context:
            self.put(b'Y'+self.context)
        if not msg.startswith(b'D'+self.context) or len(msg)>33+size:return b''
        return msg[33:]

def bind(s,ip,port,guest):
    a=address(ip)
    if (socket.AF_INET6 if a.version==6 else socket.AF_INET)!=s.family:raise Invalid('family')
    if a.version==6:s.setsockopt(socket.IPPROTO_IPV6,socket.IPV6_V6ONLY,1)
    s.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
    s.bind((str(a),0 if guest else portnum(port)))
    s.setblocking(False)

def authenticate(p,approve):
    # No reply to unauthenticated requests. Prove liveness before asking the host.
    t=p.ticket;guest=p.guest
    t.check()
    if guest:p.link((t.ip,t.port))
    challenge=secrets.token_bytes(16)
    pair=None;deadline=now()+60;due=0
    while True:
        if guest and now()>=due:
            t.check()
            p.put(b'C'+pair if pair else b'G'+challenge+bytes(16));due=now()+.25
        m,src=p.poll(deadline)
        if not m or len(m)!=33:continue
        if guest:
            if m.startswith(b'H'+challenge):
                pair=m[1:];due=0
            elif pair and m==b'A'+pair:break
        elif m[:1]==b'G' and m[17:]==bytes(16):
            if not pair:
                pair=m[1:17]+challenge;p.link(src)
            if m[1:17]==pair[:16]:p.put(b'H'+pair)
        elif pair and m==b'C'+pair:
            if not approve(src[0]):raise InterruptedError()
            t.check()
            if now()>=deadline:raise TimeoutError('approval')
            p.put(b'A'+pair);break
    p.context=pair

def rating(ms,jitter,loss):
    for grade,(r,j,l,d) in enumerate([(25,3,0,0),(65,7,0,1),(115,15,2,1),(175,25,5,2),(math.inf,math.inf,100,3)]):
        if ms<=r and jitter<=j and loss<=l:return grade,d

def quality(p):
    a=p.context;start=now();sent={};rtt={}
    while now()-start<5.65:
        if len(sent)<50 and now()-start>=len(sent)*.1:
            i=len(sent);sent[i]=now();p.put(b'P'+a+bytes([i]))
        m,_=p.poll(start+7)
        if not m:continue
        if m==b'X'+a:raise ConnectionAbortedError()
        if not p.guest and m==b'C'+a:p.put(b'A'+a)
        if len(m)!=34 or m[1:33]!=a:continue
        i=m[33]
        if i>=50:continue
        if m[:1]==b'P':p.put(b'R'+m[1:])
        elif m[:1]==b'R' and i in sent:rtt.setdefault(i,(now()-sent[i])*1000)
    if not rtt:raise TimeoutError('probes')
    ms=statistics.median(rtt.values());j=statistics.pstdev(rtt.values());l=100-2*len(rtt)
    g,d=rating(ms,j,l)
    return dict(ms=round(ms,3),jitter=round(j,3),loss=l,grade=g,recommended=d)

def manifest(w,n,t):
    import net
    # Separate checks for understandable diagnostics. No config files on the wire.
    detail=bytes(w.buf[12:52])
    seq=(b'RB05'+struct.pack('!IBB',n,t.seat,t.delay),t.game.encode('ascii'),detail[36:40],detail[28:36],detail[:28],
         *(Path(__file__).with_name(x).read_bytes() for x in ('fbneo64.exe','queue.dll')))
    return b''.join(hashlib.sha256(x).digest() for x in seq)+net.identity(w)

def compare(a,b):
    if len(a)!=256 or len(b)!=256:raise Invalid('protocol')
    for i,msg in enumerate(('protocol','game','dip','speed','initial','build','build','rom')):
        if a[i*32:i*32+32]!=b[i*32:i*32+32]:raise Invalid(msg)

def consent(p):
    # Both must explicitly opt in after seeing the link estimate.
    end=now()+60;due=0;a=p.context;other=False
    while True:
        if now()>=due:
            p.put(b'J'+a);due=now()+.2
        m,_=p.poll(end)
        if m==b'X'+a:raise ConnectionAbortedError()
        if m==b'J'+a:
            p.put(b'K'+a);other=True
        if m==b'K'+a and other:
            for _ in range(3):p.put(b'J'+a);p.put(b'K'+a)
            return

def barrier(p,meta):
    # Latch acknowledgements independently of their arrival order. Send the
    # first ready indication immediately, not at the next retry interval.
    a=p.context;limit=now()+14;due=0
    matched=ready=ack=False
    while True:
        if now()>=due:
            p.put(b'M'+a+meta)
            if matched:p.put(b'S'+a)
            due=now()+.15
        m,_=p.poll(limit)
        if not m or m[1:33]!=a:continue
        if m==b'X'+a:raise ConnectionAbortedError()
        if m==b'J'+a:p.put(b'K'+a)
        if m[:1]==b'M':
            compare(meta,m[33:])
            if not matched:
                matched=True
                p.put(b'M'+a+meta)
                p.put(b'S'+a)
                if ready:p.put(b'Y'+a)
        elif m==b'S'+a:
            ready=True
            if matched:p.put(b'Y'+a)
        elif m==b'Y'+a and matched:
            ack=True
        if matched and ready and ack:
            for _ in range(2):p.put(b'S'+a);p.put(b'Y'+a)
            break
    p.game=True

def session(t,local,guest,approve,report,cfg,n=SESSION_FRAMES,auto=False,ready=None):
    import live
    t.check()
    family=socket.AF_INET6 if address(t.ip).version==6 else socket.AF_INET
    here=address(local)
    if here.is_loopback!=address(t.ip).is_loopback:raise Invalid('family')
    if auto and not here.is_loopback:raise Invalid('local')
    if not 60<=n<=SESSION_FRAMES or guest not in (0,1):raise Invalid('options')
    # Only test harnesses on loopback may inject impairments.
    if not auto:
        cfg={k:cfg[k] for k in ('mode','volume','hold','stats','diagnostic','ra','view_mode') if k in cfg}
    with socket.socket(family,socket.SOCK_DGRAM) as s:
        bind(s,local,t.port,guest)
        p=Pipe(s,t,guest,live.cancelled)
        if ready:ready.set()
        authenticate(p,approve)
        try:
            if cfg.get('diagnostic') is not None:
                cfg['diagnostic'].update(match_id=hashlib.sha256(b'diagnostics-v1'+p.context).hexdigest()[:24],
                    family=here.version,guest=bool(guest),seat=1+(t.seat^int(guest)),protocol=5,game=t.game)
            report('testing',{})
            metrics=quality(p)
            if report('quality',metrics) is False:raise InterruptedError()
            consent(p)
            with live.Worker(auto,cfg.get('mode'),cfg.get('volume',10),cfg.get('hold',0),game=t.game,display=cfg.get('view_mode')) as w:
                try:meta=manifest(w,n,t)
                except (KeyError,FileNotFoundError,ValueError):raise Invalid('rom') from None
                entry=now()
                barrier(p,meta)
                elapsed=now()-entry
                report('matched',metrics)
                result=live.play(w,p,p.context,t.seat^int(guest),t.delay,n,auto,0,cfg)
                result['preflight']=metrics
                result['barrier_ms']=round(1000*elapsed,3)
                return result
        finally:
            try:
                if p.game:p.send(live.tag(p.context,b'bye'))
                else:p.put(b'X'+p.context)
            except OSError:pass
