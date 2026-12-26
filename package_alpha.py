"""Build release candidates using clean committed inputs. Never uploads."""
from pathlib import Path
import os,subprocess,json,zipfile,hashlib
from prepare_runtime import ROOT,verify,sha,allowed
os.chdir(ROOT)
verify()
def git(*args):return subprocess.check_output(['git',*args])
ref=git('rev-parse','HEAD').decode().strip()
if git('status','--porcelain','--untracked-files=no'):raise ValueError('uncommitted sources')
folder=ROOT/'scratch'/'kits'/ref[:8]
folder.mkdir(parents=True,exist_ok=False)
src=folder/'CPS17-alpha.2-source.zip'
binfile=folder/'CPS17-alpha.2-win64.zip'
git('archive','--format=zip','--output='+str(src),ref)
with zipfile.ZipFile(src,'a',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for rec in json.loads(Path('sources.lock').read_text()):
        f=Path(rec['path'])
        # Third-party binary tool inputs come from the pinned upstream sites.
        if f.name not in ('sodium-1022.tar.gz','python-3.14.11-amd64.zip'):z.write(f,f.as_posix())
    z.writestr('SOURCE-REVISION.txt',ref+'\n')
files='Friend.cmd Test-Direct.cmd front.py lobby.py diagnostics.py net.py procstats.py engine.py worker.py sim.py contact.py live.py direct.py pair.py channel.py loopback_pair.py loopback_check.py fbneo64.exe queue.dll rbcrypto.dll games.py rom-index.json cps-low-latency/ra-games.csv cps-low-latency/ra-versions.csv Compare-Logs.cmd compare.py GAMES.md cps-low-latency/fbneo64.ini src/license.txt LICENSE.md cps-low-latency/THIRD-PARTY.md sodium.LICENSE ggpo/LICENSE README.md README-ja.md BUILD.md INTERNET-ja.md NOTICES.md sources.lock'.split()
for base in ['third-party','cps-low-latency/licenses']:
    files.extend(sorted(str(f.as_posix()) for f in Path(base).rglob('*') if f.is_file()))
with zipfile.ZipFile(binfile,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z,zipfile.ZipFile(src) as s:
    for f in files:
        if f.endswith(('.exe','.dll')):z.write(f)
        else:z.writestr(f,s.read(f))
    for line in Path('runtime/FILES.sha256').read_text().splitlines():
        digest,f=line.split('  ',1)
        path=Path('runtime')/f
        if not allowed(f) or sha(path)!=digest:raise ValueError(f)
        z.write(path)
    z.write('runtime/python314._pth');z.write('runtime/FILES.sha256')
    z.writestr('roms/README.txt','See GAMES.md for game and parent archives. Game files are not supplied.\n')
    z.writestr('SOURCE-REVISION.txt',ref+'\n')
checks=[]
for p in [src,binfile]:
    with zipfile.ZipFile(p) as z:
        if z.testzip():raise ValueError('ZIP checksum')
        for f in z.namelist():
            if f.startswith('scratch/'):
                if p!=src:raise ValueError(f)
                continue
            if f.lower().endswith(('.zip','.sav','.fs','.log','.dmp','.pyc','.nv','.rom')):raise ValueError(f)
            b=z.read(f).lower()
            for name in [str(ROOT),str(Path.home()),Path.home().name]:
                if len(name)>=4 and any(name.lower().encode(e) in b for e in ['utf8','utf-16-le']):raise ValueError('personal data '+f)
    checks.append(sha(p)+'  '+p.name)
    print(p.name,p.stat().st_size,flush=True)
(folder/'SHA256SUMS.txt').write_text('\n'.join(checks)+'\n')
print(ref,flush=True)
