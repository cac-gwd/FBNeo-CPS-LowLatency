"""Realtime per-peer controls and loopback impairment."""
from worker import *
from collections import Counter
import heapq,random,statistics
import procstats as psutil
def source(mode,i,side,buf):
    if mode=='pressure':
        from pressure import exercise
        return exercise(i,side)
    if mode=='contact':
        from contact import script
        return (script(i,2243)>>(12*side))&4095
    if mode=='none':return 0
    if mode=='keyboard':
        return sum(1<<j for j,k in enumerate([53,49,38,40,37,39,65,83,68,90,88,67]) if c.windll.user32.GetAsyncKeyState(k)&32768)
    if mode=='stick' or mode.startswith('pad'):return struct.unpack_from('<I',buf,52)[0]&4095
    if mode=='auto' or i<2100:return (controls(i+1)>>(side*12))&4095
    fwd,back=(16,32) if side else (32,16)
    t=i%80
    if mode=='idle':return 0
    if mode=='low':return back|8
    if mode=='guard':return back
    if mode=='walk':return fwd if t<40 else back
    if mode=='jump':return (4|fwd if t<4 else 2048 if 18<t<24 else 0)
    if mode=='jab':return 64 if t%20<3 else 0
    if mode=='fire':return 8 if t<3 else 8|fwd if t<6 else fwd|64 if t<9 else 0
    if mode=='mix':return back if t<40 else fwd|(128 if t%10<4 else 0)
    raise ValueError('input')
class Link:
 def __init__(self,cfg,side):
    self.side=side;self.cfg=cfg;self.heap=[];self.r=random.Random(501+side)
    self.count=self.dropped=self.last=self.reorder=0
    self.delays=[];self.block=0
 def push(self,now,d):
    self.count+=1
    # Use the same impairment draws on both runs for each input number.
    rng=random.Random(501+self.cfg.get("seed",0)+d[1]*7919+self.side) if isinstance(d,tuple) and d[1]>=0 else self.r
    c=self.cfg
    if self.count%300==200:self.block=now+c.get('pause',0)/1000
    if now<self.block or (self.count-1)%300 in range(199,199+c.get('burst',0)) or rng.random()*100<c.get('loss',0):
        self.dropped+=1;return
    j=c.get('jitter',0)
    ms=max(0,c.get('rtt',0)/2+rng.uniform(-j,j))
    if rng.random()*100<c.get('swap',0):ms+=35
    if len(self.heap)<128:heapq.heappush(self.heap,(now+ms/1000,self.count,now,d))
 def pop(self,now):
    _,num,t,d=heapq.heappop(self.heap)
    self.reorder+=num<self.last;self.last=max(num,self.last)
    self.delays.append((now-t)*1000)
    return d
def position(pid,front,tile=None):
    import ctypes.wintypes as wt
    user=c.windll.user32
    @c.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
    def visit(hwnd,data):
        p=wt.DWORD()
        user.GetWindowThreadProcessId(hwnd,c.byref(p))
        if p.value==pid and user.IsWindowVisible(hwnd):
            if tile is not None:
                width=user.GetSystemMetrics(0)//2
                user.SetWindowPos(hwnd,0,width*tile,0,width,min(user.GetSystemMetrics(1)-60,width*3//4),0x4010)
            else:user.SetWindowPos(hwnd,0 if front else 1,0,0,0,0,0x4013)
        return True
    user.EnumWindows(visit,0)

def hide_bot(pid):
    # Restrict to the top-level windows of this fresh, muted worker.
    import ctypes.wintypes as wt
    user=c.windll.user32
    user.IsWindowVisible.argtypes=[wt.HWND]
    user.ShowWindow.argtypes=[wt.HWND,c.c_int]
    remaining=[]
    @c.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
    def visit(hwnd,data):
        p=wt.DWORD()
        user.GetWindowThreadProcessId(wt.HWND(hwnd),c.byref(p))
        if p.value==pid and user.IsWindowVisible(hwnd):
            user.ShowWindow(hwnd,0)
            if user.IsWindowVisible(hwnd):remaining.append(hwnd)
        return True
    user.EnumWindows(visit,0)
    if remaining:raise RuntimeError('bot window still visible')
