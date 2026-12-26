"""Two isolated, loopback-only HSF2J peers."""
import secrets, multiprocessing as mp, traceback
import direct
def peer(t,guest,ready,out,n,cfg):
    try:
        if t.ip not in ('127.0.0.1','::1'):raise ValueError('loopback only')
        diagnostic={}
        r=direct.session(t,t.ip,guest,lambda x:x==t.ip,lambda *v:None,dict(cfg,volume=2,stats=0,diagnostic=diagnostic),n,True,ready)
        from diagnostics import summary
        r['diagnostic']=summary(diagnostic)
        out.put(r)
    except Exception as ex:
        out.put(dict(error=type(ex).__name__))
        traceback.print_exc()
def start(ip,seat,d,n,cfg,game='hsf2j'):
    t=direct.Ticket(ip,30000+secrets.randbelow(13000),seat,d,game=game)
    ready=mp.Event();out=mp.Queue()
    ps=[mp.Process(target=peer,args=(t,g,ready,out,n,cfg)) for g in (False,True)]
    try:
        ps[0].start()
        if not ready.wait(10):raise TimeoutError("host")
        ps[1].start()
        rows=[out.get(timeout=75+n/40) for _ in ps]
        for p in ps:p.join(8)
        assert all(p.exitcode==0 for p in ps) and all('digest' in r for r in rows),[r.get('error') for r in rows]
        if rows[0]['digest']!=rows[1]['digest']:raise ValueError('desync')
        if rows[0]['diagnostic']['match_id']!=rows[1]['diagnostic']['match_id']:raise ValueError('diagnostic ID')
        return dict(match=True,frames=n,delay=d,hostSeat=seat+1,version=6 if ip=='::1' else 4,profile=cfg,results=sorted(rows,key=lambda x:x['role']))
    finally:
        for p in ps:
            if p.is_alive():p.terminate();p.join()
