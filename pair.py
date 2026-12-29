import live, time, json, sys, secrets, traceback
from worker import ROOT
import multiprocessing as mp

def peer(role,port,code,d,n,auto,cfg,ready,results,stop,updates=None):
    if updates is not None:live.status=updates.put
    live.cancelled=stop.is_set
    cfg['counters']={}
    try:
        result=live.session(role,'127.0.0.1',port,code,d,n,auto,0,ready,cfg)
        results.put(result)
    except Exception as ex:
        results.put(dict(role=role,cadence=cfg["counters"],error=type(ex).__name__,reason=str(ex)[:64] if isinstance(ex,(TimeoutError,ValueError)) else ''))
        if auto:traceback.print_exc()
        stop.set()

def pair(name,n,d,modes,profile,manual=None,stop=None,updates=None):
    directory=ROOT/'scratch'/name
    directory.mkdir(exist_ok=True,parents=True)
    ready=mp.Event();results=mp.Queue();code=secrets.token_bytes(16)
    stop=stop or mp.Event()
    port=30000+secrets.randbelow(14000)
    peers=[]
    for role in (0,1):
        cfg=dict(profile,mode=modes[role],progress=str(directory/f'p{role}.txt'))
        cfg.update(profile.get(str(role),{}))
        if manual!=None:
            cfg.update(volume=profile.get('volume',10) if role==manual else 0,focus=role==manual)
            cfg['hidden_bot']=(role!=manual and profile.get('view')=='solo' and
                               modes[role] in ('auto','none','idle','low','guard','walk','jump','jab','fire','mix','pressure'))
        else:cfg.update(volume=2,stats=0)
        p=mp.Process(target=peer,args=(role,port,code,d,n,manual==None,cfg,ready,results,stop,updates if role==manual else None))
        peers.append(p);p.start()
        if not role:ready.wait(7)
    data=[]
    import queue
    while len(data)<2:
        try:data.append(results.get(timeout=1))
        except queue.Empty:
            if not any(p.is_alive() for p in peers):break
    for p in peers:p.join(8)
    ok=len(data)==2 and 'digest' in data[0] and data[0]['digest']==data[1].get('digest') and all(p.exitcode==0 for p in peers)
    info=dict(profile=profile,delay=d,modes=modes,frames=n,match=ok,results=sorted(data,key=lambda r:r['role']))
    (directory/'summary.json').write_text(json.dumps(info,indent=1))
    print(name,ok,[(r.get('inputs'),r.get('audio'),r.get('error')) for r in data],flush=True)
    return info

cases={'A':(10,0,0,0,0),'B':(15,50,0,0,0),'C':(20,100,1,8,1),'D':(15,150,1,10,3)}
if __name__=='__main__':
    for k in sys.argv[1:]:
        minutes,rtt,d,j,l=cases[k]
        record=pair('long'+k,round(minutes*60*59.63),d,['auto','auto'],dict(rtt=rtt,jitter=j,loss=l))
        if not record['match']:sys.exit(1)
