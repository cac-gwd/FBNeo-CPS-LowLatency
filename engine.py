from worker import *
import statistics,json
dll=c.CDLL(str(ROOT/'queue.dll'))
queue=dll.queue
def pct(t):
    x=sorted(t)
    return [round(x[int((len(x)-1)*p)],4) for p in (.5,.95,.99)] if x else []
class Engine:
 def __init__(self,w,role):
    self.w,self.role=w,role
    self.next=self.known=0
    self.local={};self.history={};self.roll=[];self.cost=[];self.step=[]
    queue(0,0,0)
 def simulate(self,i):
    other=queue(2,i,0)
    mask=(self.local[i]<<(12*self.role))|(other<<(12*(1-self.role)))
    if hasattr(self,"inputs"):self.inputs[i]=mask
    s=self.w.cmd(1,mask)
    if hasattr(self,'channel'):
        from channel import HZ
        self.channel.use(i,struct.unpack_from('<q',self.w.buf,128)[0]/HZ)
    if s[0]!=i+1:raise ValueError('worker clock')
    self.history[i]=(s[1],s[3],s[4])
 def advance(self,v):
    if self.next-self.known>=8:raise TimeoutError('8-frame cap')
    t=time.perf_counter()
    self.local[self.next]=v
    self.simulate(self.next)
    self.next+=1
    self.step.append(1000*(time.perf_counter()-t))
 def confirm(self,values):
    if not values:return
    for v in values:
        if not 0<=v<4096 or self.known>self.next+8:raise ValueError('input range')
        first=queue(1,self.known,v)
        self.known+=1
    if first>=0:
        start=time.perf_counter()
        depth=self.next-first
        if not 1<=depth<=8:raise ValueError('rollback depth')
        self.w.cmd(2,first)
        queue(3,first,0)
        for i in range(first,self.next):self.simulate(i)
        self.cost.append(1000*(time.perf_counter()-start))
        self.roll.append(depth)
    for i in tuple(self.local):
        if i<self.known:del self.local[i]
 def stats(self):
    return dict(rollbacks=len(self.roll),maximum=max(self.roll,default=0),mean=round(sum(self.roll)/max(len(self.roll),1),3),replay_ms=pct(self.cost),frame_ms=pct(self.step))
if __name__=='__main__':
 with Worker() as a, Worker() as b:
    e=Engine(b,0)
    expected={}
    for i in range(10000):
        v=controls(i+1)
        s=a.cmd(1,v)
        expected[i]=(s[1],s[3],s[4])
        e.advance(v&4095)
        if i%8==7:
            e.confirm([controls(j+1)>>12 for j in range(i-7,i+1)])
            for j in range(i-7,i+1):
                if e.history[j]!=expected[j]:raise RuntimeError((j,e.history[j],expected[j]))
    print(e.stats())
    Path('artificial.json').write_text(json.dumps(dict(frames=e.next,**e.stats()),indent=2))