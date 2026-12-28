"""Unpaced A/B/C/D. Delay a stream of actual opponent inputs in the GGPO queue."""
from experiment import *
from engine import Engine,pct
import json

class Trial(Engine):
    def __init__(self,w,side):
        super().__init__(w,side)
        self.images=[]; self.inputs={}
    def simulate(self,i):
        if i<self.next:
            return super().simulate(i)
        from engine import queue
        mask=(self.local[i]<<(12*self.role))|(queue(2,i,0)<<(12*(1-self.role)))
        self.inputs[i]=mask
        s,shown=preview(self.w,7,mask,self.role)
        assert s[0]==i+1
        self.history[i]=(s[1],s[3],s[4])
        self.images.append(shown)

def check(w,rows,d,lag,side):
    assert w.cmd(4)==w.initial
    configure(w,d,True)
    e=Trial(w,side)
    def deliver(end):
        e.confirm([(rows[i][3]>>(12*(1-side)))&4095 for i in range(e.known,end)])
    for i,row in enumerate(rows):
        if lag==8:
            if i and i%8==0:deliver(i)
        elif i>=lag:deliver(i-lag+1)
        e.advance((row[3]>>(12*side))&4095)
    deliver(len(rows))
    for i,row in enumerate(rows):
        if (*e.history[i],e.inputs[i])!=row:raise AssertionError((i,d,lag,side,row,e.history[i]))
    return dict(ra=d,lag=lag,side=side,**e.stats(),**compare(e.images,e.history,d))

def run(g,n):
    with Worker(game=g) as w:
        print(g,flush=True)
        rows=oracle(w,n)
        out=dict(rom=g,frames=n,ref=digest(rows),results=[])
        for d in range(CAP[g]+1):
            for lag,side in [(1,0),(8,1)]:
                r=check(w,rows,d,lag,side)
                print(g,d,lag,r['wrong'],r['rollbacks'],flush=True)
                out['results'].append(r)
                (ROOT/'scratch'/('oracle-'+g+'.json')).write_text(json.dumps(out))

if __name__=='__main__':
    for g in sys.argv[1:] or ['hsf2j']:run(g,4300 if g=='hsf2j' else 2800)
