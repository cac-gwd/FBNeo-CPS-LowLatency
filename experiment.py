"""Run-ahead for the local worker only. Keep canonical frame hashes separate."""
from worker import *
import hashlib
from collections import Counter
from video_options import CAP

def configure(w,depth,verify=False):
    if type(depth)!=int or not 0<=depth<=CAP.get(w.game,0):raise ValueError('unsupported RA')
    struct.pack_into('<I',w.buf,540*4,depth)
    struct.pack_into('<I',w.buf,546*4,int(verify))
    w.depth=depth

def preview(w,op,mask,role=0,pending=()):
    # Repeat the other player's current estimate. Consume no extra GGPO inputs.
    # For local delay, preview already sampled inputs in application order.
    if w.depth:
        a=b=mask
        if pending:
            shift=role*12
            base=mask&~(4095<<shift)
            a=base|(pending[0]<<shift)
            b=base|(pending[min(1,len(pending)-1)]<<shift)
        struct.pack_into('<II',w.buf,541*4,a,b)
    s=w.cmd(op,mask)
    depth,display,target=struct.unpack_from('<III',w.buf,543*4)
    if depth!=w.depth or target!=s[0]+depth:raise RuntimeError('RA frame')
    return s,display

def compare(images,history,depth):
    wrong=[i+1 for i,x in enumerate(images[:-depth] if depth else images) if x!=history[i+depth][2]]
    run=longest=0;prev=-1
    for f in wrong:
        run=run+1 if f==prev+1 else 1
        longest=max(longest,run);prev=f
    return dict(compared=len(images)-depth,wrong=len(wrong),first=wrong[:12],longest=longest,
                fight_wrong=sum(f>=2200 for f in wrong))

def oracle(w,n,fn=controls):
    rows=[]
    for i in range(n):
        x=fn(i+1)
        s=w.cmd(1,x)
        rows.append((s[1],s[3],s[4],x))
    return rows

def digest(rows):
    h=hashlib.sha256()
    for row in rows:h.update(struct.pack('!IIII',*row))
    return h.hexdigest()
