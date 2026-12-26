"""Small real-time encrypted smoke tests with independent peers and automatic volume cap."""
from loopback_pair import start
from games import GAMES
import json,sys
from pathlib import Path
if __name__=='__main__':
 for i,game in enumerate(sys.argv[1:] or list(GAMES)[:6]):
    print('DIRECT',game,flush=True)
    try:
        row=start('::1' if i%2 else '127.0.0.1',i%2,0,420,dict(rtt=22),game)
        for r in row['results']:
            assert r['checks'] and r['paint']==420 and not r['fail'] and r['diagnostic']['game']==game
            print(r['fps'],r['maximum'],r['diagnostic']['local_present_ms'],r['audio']['errors'],flush=True)
        Path('scratch/direct-'+game+'.json').write_text(json.dumps(row))
    except Exception:
        import traceback
        traceback.print_exc()
        print('FAIL',game,flush=True)
