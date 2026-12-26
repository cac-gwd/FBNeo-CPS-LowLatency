import os, tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
import direct, games, worker, diagnostics, compare

class Multi(unittest.TestCase):
    def test_codes(self):
        for game in games.GAMES:
            self.assertTrue(games.INDEX[game])
            for delay in range(4):
                t=direct.Ticket('::1',38720,1,delay,game=game)
                self.assertEqual(t,direct.Ticket.read(t.export()))
        for s in ['../hsf2j','hsf2j.exe','sfiii3','x','HSF2J','']:
            with self.assertRaises(direct.Invalid):
                direct.Ticket('::1',38720,0,0,game=s).export()

    def test_migration(self):
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,RB_P1_PROFILE=''):
            old=Path(td)/'old'
            new=Path(td)/'new'
            cfg=old/'scratch/offline/config'
            (cfg/'games').mkdir(parents=True)
            profile=cfg/'games/hsf2j.ini'
            profile.write_bytes(b'input "P1 Coin" switch 0x4000\ninput "P2 Coin" switch 0x4001\n')
            (cfg/'fbneo64.ini').write_bytes(b'nWindowSize 2\nnAudVolume 200\n')
            self.assertEqual(worker.migrate(old,new),(1,True))
            self.assertEqual(worker.migrate(old,new),(0,False))
            target=new/'scratch/offline/config'
            self.assertNotIn('Volume',(target/'fbneo64.ini').read_text())
            with patch.object(worker,'ROOT',new):
                d=new/'profile'
                (d/'config').mkdir(parents=True)
                for game in games.GAMES:
                    self.assertEqual(worker.import_buttons(d,None,game=game),1)
                    self.assertNotIn(b'P2',(d/'config/games'/(game+'.ini')).read_bytes())
                self.assertIn(b'P2',profile.read_bytes())

    def test_privacy_and_pairing(self):
        for ver,g in [(4,'hsf2j'),(5,'sfz3j')]:
            d=dict(game=g,protocol=ver,seat=1,delay=0,hold=0,frame=60,elapsed_s=1,guest=False,
                   family=4,match_id='a'*24,reason='completed',rollbacks=0,depth_counts={},
                   desync=False,ip='private',invite='private',secret='private',moves=2,pauses=1)
            clean=diagnostics.summary(d)
            self.assertNotIn('private',json.dumps(clean))
            other=dict(clean,seat=2,guest=True)
            self.assertEqual(compare.paired([clean,other])[0]['game'],g)
            with self.assertRaises(ValueError):compare.paired([clean,dict(other,game='sf2j')])
