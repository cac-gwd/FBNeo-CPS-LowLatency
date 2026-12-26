"""Offline oracle for matrix17.py. Compare all confirmed frames and 8-frame rewind."""
from worker import *
import hashlib, json, games, net
def check(g,capture=None):
    baseline=json.loads((ROOT/'scratch'/(g+'.jsonl')).read_text().splitlines()[-1])[0]
    n=baseline['confirmed']
    with Worker(game=g) as w:
        net.identity(w)
        digest=hashlib.sha256()
        for f in range(1,n+1):
            result=w.cmd(1,controls(f))
            digest.update(struct.pack('!III',result[1],result[3],result[4]))
            if capture and f==n:capture(w,g)
        assert digest.hexdigest()==baseline['digest'],g
        w.cmd(2,n-8)
        for i in range(n-7,n+1):r=w.cmd(1,controls(i))
        assert r==result,g
    print('OK',g,n,flush=True)
if __name__=='__main__':
    for g in sys.argv[1:] or games.GAMES:check(g)
