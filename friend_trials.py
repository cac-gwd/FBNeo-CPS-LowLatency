"""Only same-PC regression. Real consent/authentication and two normal devices.
Apply Link only after the loopback handshake. No effect on shipped launcher."""
import os,sys, json, time, multiprocessing as mp, secrets, traceback
from pathlib import Path
import live, direct, diagnostics, compare
from display_mode import defaults, monitors
from worker import ROOT
def peer(ticket,is_guest,event,path,n,depth,profile,view):
    try:
        os.environ['CPS3_STATE']=os.getenv('PAIR_MODES','fast,fast').split(',')[is_guest]
        os.environ['RB_MEASURE_STATE']='1'
        t=direct.Ticket.read(ticket.export())
        assert t.ip in ('127.0.0.1','::1')
        s=defaults()['screen']
        if is_guest and os.getenv('SECOND'):s=next((v for v in monitors() if v!=s),s)
        cfg=dict(mode='auto' if t.game.startswith('sfiii') else 'pressure',volume=2,hold=0,stats=0,diagnostic=dict(borderless=view=="D"),ra=depth,view_mode=dict(case=view,screen=s))
        normal=live.play
        def measured(w,p,key,role,delay,count,auto,lag,options):
            assert p.getpeername()[0]==t.ip and not auto and options['volume']==2
            return normal(w,p,key,role,delay,count,False,lag,dict(options,study=True,**profile))
        live.play=measured
        r=direct.session(t,t.ip,is_guest,lambda x:x==t.ip,lambda *v:True,cfg,n,False,event)
        d=diagnostics.summary(cfg['diagnostic'])
        f=path/('guest' if is_guest else 'host')
        f.with_suffix('.json').write_text(json.dumps(d))
        f.with_suffix('.stats').write_text(json.dumps(r))
        assert r['ra']==depth and r['paint']==n and not r['fail']
        assert r['audio']['writes']==n and not r['audio']['errors']
        assert d['confirmed']==n and d['video_checked']==n-depth
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
def run(name,game,pair,case,seat,ipver,n,views):
    n=int(n)
    root=ROOT/'scratch'/('direct-'+name)
    root.mkdir(parents=True)
    rtt,loss,jitter,d={'10':(10.4,0,0,0),'20':(20,0,0,0),'30':(30,0,0,0),'50':(50,0,0,0),'A':(22,0,0,0),'C':(100,1,8,1),'D':(150,3,10,1),'N':(0,0,0,0)}[case]
    profile=dict(rtt=rtt,loss=loss,jitter=jitter)
    t=direct.Ticket('::1' if ipver=='6' else '127.0.0.1',38720,int(seat)-1,d,game=game)
    ready=mp.Event()
    ps=[mp.Process(target=peer,args=(t,g,ready,root,n,int(pair[g]),profile,views[g])) for g in (False,True)]
    print('BEGIN',name,game,pair,profile,n,flush=True)
    try:
        ps[0].start()
        if not ready.wait(12):raise TimeoutError('host')
        ps[1].start()
        limit=time.monotonic()+90+n/42
        for p in ps:p.join(max(1,limit-time.monotonic()))
        assert all(p.exitcode==0 for p in ps)
        data=[json.loads((root/(k+'.json')).read_text()) for k in ('host','guest')]
        rows=compare.paired(data)
        a,b=[json.loads((root/(k+'.stats')).read_text()) for k in ('host','guest')]
        assert a['digest']==b['digest'] and a['oracle']==b['oracle']
        r=dict(name=name,profile=profile,rows=rows,views=views,match=True,oracle=a['oracle'])
        (root/'report.json').write_text(json.dumps(r))
        print('PASS',name,[(e['render_ms_p99'],e['deadline_over'],e['maximum'],e['video_diff'],e['audio_empty']) for e in rows],flush=True)
    finally:
        for p in ps:
            if p.is_alive():p.terminate();p.join()
if __name__=='__main__':
    for spec in sys.argv[1:]:run(*spec.split(','))
