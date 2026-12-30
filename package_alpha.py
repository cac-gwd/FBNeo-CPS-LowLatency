"""Package a reviewed public commit. No network access or distribution."""
from pathlib import Path
import subprocess, json, zipfile, sys
from prepare_runtime import ROOT, sha, allowed
import os
os.chdir(ROOT)
cache=Path(sys.argv[1]).resolve() if len(sys.argv)==2 else ROOT
def git(*args):
    return subprocess.check_output(['git',*args])
if git('status','--porcelain'):
    raise ValueError('Use a clean checkout')
ref=git('rev-parse','HEAD').decode().strip()
for item in json.loads(Path('sources.lock').read_text()):
    if sha(cache/item['path'])!=item['sha256']:
        raise ValueError(item['path'])
out=ROOT/'scratch'/('Public-alpha5-'+ref[:8])
out.mkdir(parents=True,exist_ok=False)
src=out/'CPS17-alpha.5-source.zip'
win=out/'CPS17-alpha.5-win64.zip'
git('archive','--format=zip','--output='+str(src),ref)
with zipfile.ZipFile(src,'a',zipfile.ZIP_DEFLATED) as z:
    for name in ('sodium-src.tar.gz','sodium-src.minisig','sodium.minisig'):
        z.write(cache/'scratch'/name,'scratch/'+name)
    z.writestr('SOURCE-REVISION.txt',ref+'\n')
with zipfile.ZipFile(cache/'scratch/deps314/python-3.14.11-amd64.zip') as z:
    import hashlib
    entries=sorted(hashlib.sha256(z.read(n)).hexdigest()+'  '+n for n in z.namelist() if allowed(n))
    if entries!=Path('runtime-files.sha256').read_text().splitlines():
        raise ValueError('runtime manifest')
files="""front.py transfer_settings.py preferences.py diagnostics.py net.py procstats.py engine.py worker.py sim.py contact.py live.py direct.py channel.py games.py compare.py display_mode.py experiment.py surface.py video_options.py pressure.py
README.md README-ja.md BUILD.md NOTICES.md INTERNET-ja.md GAMES.md LICENSE.md
Simulate.cmd pair.py lobby.py CHANGELOG.md Friend.cmd Compare-Logs.cmd Setup-Python.cmd setup-status.txt runtime-files.sha256 rom-index.json sources.lock sodium.LICENSE
cps-low-latency/ra-games.csv cps-low-latency/ra-versions.csv cps-low-latency/fbneo64.ini src/license.txt cps-low-latency/THIRD-PARTY.md ggpo/LICENSE SOURCE-REVISION.txt""".split()
with zipfile.ZipFile(win,'w',zipfile.ZIP_DEFLATED) as z,zipfile.ZipFile(src) as s:
    files.extend(n for n in s.namelist() if not n.endswith('/') and n.startswith(('third-party/','cps-low-latency/licenses/')))
    for f in files:z.writestr(f,s.read(f))
    for f in ('fbneo64.exe','queue.dll','rbcrypto.dll'):z.write(f)
    z.writestr('04-Logs/README.txt','Put both anonymous JSON files here. Run Compare-Logs.cmd.\n')
    z.writestr('roms/README.txt','See GAMES.md for game and parent archives. No games supplied.\n')
    z.write(src,src.name,compress_type=zipfile.ZIP_STORED)
checks=[]
for p in [src,win]:
    with zipfile.ZipFile(p) as z:
        if z.testzip() or len(set(z.namelist()))!=len(z.namelist()):raise ValueError('ZIP')
        for f in z.namelist():
            if f.startswith(('runtime/','Saved-Logs/','.git/')) or f.lower().endswith(('.sav','.fs','.log','.dmp','.pyc','.nv','.rom','.pyd','.pdb','.pem','.key')):raise ValueError(f)
            if f.endswith('.zip') and (p!=win or f!=src.name):raise ValueError(f)
            b=z.read(f).lower()
            for name in [str(ROOT),str(Path.home()),Path.home().name]:
                if len(name)>=4 and any(name.lower().encode(e) in b for e in ['utf8','utf-16-le']):raise ValueError('personal data '+f)
    checks.append(sha(p)+'  '+p.name)
    print(p.name,p.stat().st_size,flush=True)
(out/'SHA256SUMS.txt').write_text('\n'.join(checks)+'\n')
print(out,ref,flush=True)
