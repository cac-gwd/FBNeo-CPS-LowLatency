"""Defensive unit checks and opt-in two-process lifecycle (loopback only)."""
from direct import *
import unittest, multiprocessing as mp,sys,json
from dataclasses import replace
class DirectChecks(unittest.TestCase):
    def test_seal(self):
        t=Ticket('::1',38720,0,1)
        a,b=Envelope(t,0),Envelope(t,1)
        first=a.packet(b'input')
        self.assertIsNone(a.accept(first))
        for untrusted in [first[:-1],first+b'x',b'',bytes(500),first[:8]+bytes(20)+first[28:]]:
            self.assertIsNone(b.accept(untrusted))
        for wrong in [replace(t,key=secrets.token_bytes(32)),replace(t,sid=secrets.token_bytes(16))]:
            self.assertIsNone(Envelope(wrong,1).accept(first))
        self.assertEqual(b.accept(a.packet(b'new')),b'new')
        self.assertEqual(b.accept(first),b'input')
        self.assertIsNone(b.accept(first))
        old=a.packet(b'old')
        for i in range(130):b.accept(a.packet(b'next'))
        self.assertIsNone(b.accept(old))
    def test_invite(self):
        for ip in ['::1','127.0.0.1']:
            x=Ticket(ip,23456,1,1);self.assertEqual(Ticket.read(x.export()),x)
            self.assertNotIn(ip,repr(x))
            for bad in [x.export()+'!',x.export().replace('HSF2J4','HSF2J3'),'file:///example','https://invalid','1'*800]:
                with self.assertRaises(Invalid):Ticket.read(bad)
            with self.assertRaises(Invalid):replace(x,issued=0).check()
    def test_ip(self):
        self.assertEqual(endpoint('[::1]:38720','',6),('::1',38720))
        self.assertEqual(endpoint('127.0.0.1:1234','',4),('127.0.0.1',1234))
        for ip in ['::','0.0.0.0','ff02::1','::ffff:127.0.0.1','fe80::1%4','127.0.0.255','host.example','224.0.0.1']:
            with self.assertRaises(Invalid):address(ip)
        for p in ('+80','0','65536','99999999',''):
            with self.assertRaises(Invalid):portnum(p)
        with self.assertRaises(Invalid):endpoint('::1',38720,4)
    def test_metadata(self):
        for k,field in enumerate(('protocol','game','dip','speed','initial','build','build','rom')):
            b=bytearray(256);b[k*32]=1
            with self.assertRaisesRegex(Invalid,field):compare(bytes(256),bytes(b))
    def test_summary_has_no_free_text(self):
        from diagnostics import summary
        t=Ticket('127.0.0.1',38720,1,0)
        private=t.export()
        record=dict(ip=t.ip,invite=private,key=t.key,username='private-user',
                    match_id=private,seat=private,frame=13,reason='completed',
                    state=t.ip,local_input_ms=[1,2,private],hold=float('nan'),
                    depth_counts={1:2,9:5,private:1},preflight=dict(ms=2,jitter=t.ip),
                    peers=[dict(role=0,audio=dict(writes=18,ip=t.ip),error=private)])
        self.assertEqual(summary(record),dict(frame=13,reason='completed',depth_counts={1:2},
                         preflight=dict(ms=2),peers=[dict(role=0,audio=dict(writes=18),error='error')]))

    def test_waiting_host_releases_single_port(self):
        import live
        from unittest.mock import patch
        for family,ip in [(socket.AF_INET,'127.0.0.1'),(socket.AF_INET6,'::1')]:
            with socket.socket(family,socket.SOCK_DGRAM) as a:
                a.bind((ip,0));port=a.getsockname()[1]
            ready=threading.Event();stop=threading.Event();result=[]
            def wait():
                try:session(Ticket(ip,port,1,1),ip,0,lambda _:False,lambda *args:None,{},ready=ready)
                except InterruptedError:result.append('cancelled')
            with patch.object(live,'cancelled',stop.is_set):
                host=threading.Thread(target=wait)
                host.start()
                try:
                    self.assertTrue(ready.wait(3))
                    with socket.socket(family,socket.SOCK_DGRAM) as probe:
                        with self.assertRaises(OSError):bind(probe,ip,port,False)
                    with socket.socket(family,socket.SOCK_DGRAM) as peer:
                        bind(peer,ip,port,True)
                        self.assertNotIn(peer.getsockname()[1],(0,port))
                finally:
                    stop.set();host.join(2)
                self.assertFalse(host.is_alive())
                self.assertEqual(result,['cancelled'])
            with socket.socket(family,socket.SOCK_DGRAM) as probe:bind(probe,ip,port,False)

    def test_cancel(self):
        for family,ip in [(socket.AF_INET,'127.0.0.1'),(socket.AF_INET6,'::1')]:
            with socket.socket(family,socket.SOCK_DGRAM) as a:
                a.bind((ip,0));port=a.getsockname()[1]
            with socket.socket(family,socket.SOCK_DGRAM) as a,socket.socket(family,socket.SOCK_DGRAM) as b:
                bind(a,ip,port,False)
                with self.assertRaises(OSError):bind(b,ip,port,False)
                t=Ticket(ip,port,0,0)
                with self.assertRaises(InterruptedError):authenticate(Pipe(a,t,False,lambda:True),lambda src:True)
            with socket.socket(family,socket.SOCK_DGRAM) as a:bind(a,ip,port,False)
    def test_wrong_code_no_response(self):
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as a,socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as b:
            a.bind(('127.0.0.1',0));a.setblocking(False)
            b.bind(('127.0.0.1',0));b.settimeout(.1)
            t=Ticket(*a.getsockname(),0,1)
            bad=Envelope(replace(t,key=secrets.token_bytes(32)),1)
            b.sendto(bad.packet(b'G'+bytes(32)),a.getsockname())
            start=now()
            with self.assertRaises(InterruptedError):authenticate(Pipe(a,t,False,lambda:now()-start>.15),lambda x:self.fail('approval'))
            with self.assertRaises(socket.timeout):b.recv(512)
    def test_rating(self):
        self.assertEqual(rating(20,1,0),(0,0))
        self.assertGreater(rating(20,1,8)[0],2)
        self.assertGreater(rating(20,35,0)[0],2)

def exercise(t,g,event,result,action):
    import live
    workers=[];diag={}
    class Isolated(live.Worker):
        def __init__(self,*args):
            super().__init__(*args);workers.append(self)
    live.Worker=Isolated
    def stop():
        return action=='cancel' and g and workers and struct.unpack_from('<I',workers[0].buf,60)[0]>=45
    live.cancelled=stop
    try:
        x=session(t,t.ip,g,lambda addr:True,lambda *v:None,dict(mode='auto',volume=2,stats=0,diagnostic=diag),130,True,event)
        assert diag['reason']=='completed' and diag['checks'] and not diag['desync']
        from diagnostics import summary
        assert summary(diag)==diag
        assert t.ip not in json.dumps(diag) and t.export() not in json.dumps(diag)
        result.put((g,'ok',x['digest'],diag['match_id']))
    except Exception as ex:result.put((g,type(ex).__name__,'',diag.get('match_id'),diag.get('reason')))
def lifecycle():
    for ip in ('127.0.0.1','::1'):
        port=33000+secrets.randbelow(10000)
        for i,action in enumerate(('cancel','reconnect','rematch')):
            t=Ticket(ip,port,i%2,1)
            event=mp.Event();out=mp.Queue()
            ps=[mp.Process(target=exercise,args=(t,g,event,out,action)) for g in (0,1)]
            ps[0].start();assert event.wait(6);ps[1].start()
            rows=sorted(out.get(timeout=50) for _ in ps)
            for p in ps:p.join(8);assert p.exitcode==0
            assert rows[0][3] and rows[0][3]==rows[1][3]
            if not i:assert rows[1][4]=="local_cancel" and rows[0][4] in ("remote_close","timeout")
            if i:assert rows[0][1:]==rows[1][1:] and rows[0][1]=='ok'
            else:assert rows[1][1]=='InterruptedError' and rows[0][1] in ('ConnectionAbortedError','ConnectionResetError','TimeoutError')
            with socket.socket(socket.AF_INET6 if ':' in ip else socket.AF_INET,socket.SOCK_DGRAM) as s:bind(s,ip,port,False)
            print('IPv6' if ':' in ip else 'IPv4',action,rows[0][1],rows[1][1],flush=True)
if __name__=='__main__':
    if 'lifecycle' in sys.argv:lifecycle()
    else:unittest.main()