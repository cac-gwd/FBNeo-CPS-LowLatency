"""In-process checks. No external connections or changes to the clipboard."""
import os, tempfile, unittest, struct, socket, json, time
from pathlib import Path
from dataclasses import replace
import direct, net, worker, live
class Boundaries(unittest.TestCase):
    def test_session_length(self):
        from inspect import signature
        n=net.SESSION_FRAMES
        self.assertEqual(n,108000)
        for start in (direct.session,live.session):
            self.assertEqual(signature(start).parameters['n'].default,n)
        ticket=direct.Ticket('127.0.0.1',38720,0,1)
        with self.assertRaisesRegex(direct.Invalid,'options'):
            direct.session(ticket,ticket.ip,0,None,None,{},n+1)
        with self.assertRaises(ValueError):
            live.session(0,ticket.ip,ticket.port,bytes(16),1,n+1)
        key=os.urandom(32)
        for f in (35999,36000,65535,65536,89999,90000,n-1,n):
            msg=net.PACK.pack(b'RBL1',1,1,f,f-1,0,*([1]*12))
            parsed=net.parse(key,net.tag(key,msg),0,f+8,n)
            if f==n:self.assertIsNone(parsed)
            else:self.assertEqual(parsed[:2],(f,f-1))

    def test_payload(self):
        key=os.urandom(32)
        def parse(f=100,cf=90,side=1,v=42,ver=1):
            data=net.PACK.pack(b'RBL1',side,ver,f,cf,0,*([v]*12))
            return net.parse(key,net.tag(key,data),0,108,1200)
        self.assertTrue(parse())
        for wrong in [dict(f=109),dict(f=9),dict(cf=-2),dict(cf=100),dict(side=0),dict(v=4096),dict(ver=0)]:
            self.assertIsNone(parse(**wrong))
        for n in [0,1,41,4000]:self.assertIsNone(net.parse(key,bytes(n),0,108,1200))
    def test_no_external_sim(self):
        with self.assertRaises(direct.Invalid):direct.address('0.0.0.0')
        with self.assertRaises(direct.Invalid):direct.address('::')
    def test_context(self):
        t=direct.Ticket('::1',38720,0,1)
        a=direct.Envelope(t,False);b=direct.Envelope(t,True)
        with self.assertRaises(direct.Invalid):a.packet(bytes(321))
        self.assertEqual(b.accept(a.packet(bytes(320))),bytes(320))
        with self.assertRaises(direct.Invalid):replace(t,issued=int(time.time())-601).check()
    def test_window_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            cfg=root/'scratch/offline/config/fbneo64.ini'
            self.assertEqual(worker.window_settings(root),'')
            cfg.parent.mkdir(parents=True)
            cfg.write_bytes(b'nWindowPosX 32\r\nnWindowPosY 46\r\nnWindowSize 2\r\nnAudVolume 1\r\nbRunAhead 2\r\n')
            self.assertEqual(worker.window_settings(root).split(),
                             ['nWindowSize','2','nWindowPosX','32','nWindowPosY','46'])
            for data in (b'nWindowPosX 42',b'nWindowPosX -32000\nnWindowPosY -32000',
                         b'nWindowPosX -1\nnWindowPosY -1',b'nWindowSize 123\nnWindowPosX 1x\nnWindowPosY 0'):
                cfg.write_bytes(data)
                self.assertEqual(worker.window_settings(root),'')

    def test_profile(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);s=d/'hsf2j.ini';(d/'config').mkdir()
            b=b'input "P1 Weak Punch" switch 0x4001\ninput "P2 Start" switch 0x0102\n'
            s.write_bytes(b)
            prev=os.environ.get('RB_P1_PROFILE')
            try:
                os.environ['RB_P1_PROFILE']=str(s)
                for _ in range(2):
                    self.assertEqual(worker.import_buttons(d,d),1)
                    copied=(d/'config/games/hsf2j.ini').read_bytes()
                    self.assertIn(b'0x4001',copied);self.assertNotIn(b'P2',copied)
                    self.assertEqual(s.read_bytes(),b)
            finally:
                if prev is None:os.environ.pop('RB_P1_PROFILE',None)
                else:os.environ['RB_P1_PROFILE']=prev
if __name__=='__main__':unittest.main()
