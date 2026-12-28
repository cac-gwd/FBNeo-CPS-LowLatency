"""Preference isolation and limitations verified without changing a user's data."""
import tempfile,unittest
from video_options import *
from diagnostics import summary
class Preferences(unittest.TestCase):
    def test_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.assertEqual(len(GAMES),17)
            for g in GAMES:
                v=read(g,root)
                self.assertEqual(resolve(g,v['ra']),REC[g])
                self.assertEqual(v['full'],g=='hsf2j')
                for level in range(CAP[g]+1):
                    v.update(ra=level,full=bool(level),screen='test')
                    write(g,v,root)
                    self.assertEqual(read(g,root),v)
                    self.assertEqual(resolve(g,read(g,root)['ra']),level)
            for g in GAMES:
                self.assertEqual(read(g,root)['ra'],CAP[g])
                write(g,dict(ra=None,full=False,screen=''),root)
                self.assertEqual(resolve(g,read(g,root)['ra']),REC[g])
    def test_bad_preference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for v in [True,-1,2,3,'1']:
                write('sfiii3nr1',dict(ra=v),root)
                self.assertIsNone(read('sfiii3nr1',root)['ra'])
                with self.assertRaises(ValueError):resolve('sfiii3nr1',v)
            (root/'scratch/view-hsf2j.json').write_bytes(b'{')
            self.assertIsNone(read('hsf2j',root)['ra'])
            with self.assertRaises(ValueError):read('../other',root)
    def test_filter(self):
        self.assertEqual(summary(dict(ra=2,borderless=True,screen='private',address='private',key='private')),dict(ra=2,borderless=True))
if __name__=='__main__':unittest.main()
