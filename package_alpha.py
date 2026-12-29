"""Build release candidates using clean committed inputs. Never uploads."""
from pathlib import Path
import os,subprocess,json,zipfile,hashlib,sys
from prepare_runtime import ROOT,verify,sha,allowed
os.chdir(ROOT)
cache=Path(sys.argv[1]) if len(sys.argv)==2 else ROOT
for item in json.loads(Path('sources.lock').read_text()):
    if sha(cache/item['path'])!=item['sha256']:raise ValueError(item['path'])
def git(*args):return subprocess.check_output(['git',*args])
ref=git('rev-parse','--verify',os.getenv('PACKAGE_REVISION','HEAD')+'^{commit}').decode().strip()
if git('rev-parse',ref+'^{tree}')!=git('rev-parse','HEAD^{tree}'):raise ValueError('source tree mismatch')
if git('status','--porcelain','--untracked-files=no'):raise ValueError('uncommitted sources')
folder=ROOT/'scratch'/('Friend-CPS17-alpha4-'+ref[:8])/'02-Send'
folder.mkdir(parents=True,exist_ok=False)
src=folder/'CPS17-alpha.4-source.zip'
binfile=folder/'CPS17-alpha.4-win64.zip'
runtime_py='front.py diagnostics.py net.py procstats.py engine.py worker.py sim.py contact.py live.py direct.py channel.py games.py compare.py display_mode.py experiment.py surface.py video_options.py pressure.py'.split()
docs='README.md README-ja.md BUILD.md NOTICES.md INTERNET-ja.md GAMES.md LICENSE.md'.split()
base='Simulate.cmd pair.py lobby.py CHANGELOG.md Friend.cmd Compare-Logs.cmd rom-index.json sources.lock sodium.LICENSE'.split()+docs+runtime_py
source_paths=base+('src ggpo third-party cps-low-latency makefile makefile.burn_rules makefile.burner_win32_rules makefile.mingw build-direct.ps1 build-rollback.sh sodium_bridge.c .gitattributes .gitignore'.split())
source_paths+='prepare_runtime.py package_alpha.py generate_index.py integrated_checks.py direct_checks.py boundary_checks.py multi_checks.py friend_trials.py depth_report.py check_ra.py'.split()
# Include all tracked build sources, never the local test workspace.
git('archive','--format=zip','--output='+str(src),ref,'--',*source_paths)
with zipfile.ZipFile(src,'a',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for rec in json.loads(Path('sources.lock').read_text()):
        f=Path(rec['path'])
        # Third-party binary tool inputs come from the pinned upstream sites.
        if f.name not in ('sodium-1022.tar.gz','python-3.14.11-amd64.zip'):z.write(cache/f,f.as_posix())
    z.writestr('SOURCE-REVISION.txt',ref+'\n')
files=base+'fbneo64.exe queue.dll rbcrypto.dll cps-low-latency/ra-games.csv cps-low-latency/ra-versions.csv cps-low-latency/fbneo64.ini src/license.txt cps-low-latency/THIRD-PARTY.md ggpo/LICENSE'.split()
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
    z.writestr('04-Logs/README.txt','Put both anonymous JSON files here. Run Compare-Logs.cmd.\n')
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
