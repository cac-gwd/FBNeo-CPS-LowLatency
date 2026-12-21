"""Build offline from pinned official archives in scratch/deps314; no network access."""
from pathlib import Path
import hashlib,json,sys,zipfile,tarfile
ROOT=Path(__file__).resolve().parent
DEPS=ROOT/'scratch/deps314'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
    for item in json.loads((ROOT/'sources.lock').read_text(encoding='utf8')):
        p=ROOT/item['path']
        if sha(p)!=item['sha256']:raise ValueError(p.name)
def allowed(s):
    if s in ('python.exe','python314.dll','python3.dll','LICENSE.txt'):return True
    if s.startswith('DLLs/'):
        return s[5:] in ('libffi-8.dll','tcl90.dll','tcl9tk90.dll','libtommath.dll','zlib1.dll') or s[5:] in {x+'.pyd' for x in 'select unicodedata _ctypes _multiprocessing _queue _socket _tkinter _decimal _bz2 _lzma _zstd'.split()}
    if s.startswith('Lib/') and s.endswith('.py'):
        return not set(s.split('/')[1:]).intersection('site-packages test tests ensurepip idlelib distutils lib2to3 turtledemo unittest pydoc_data venv pip antigravity.py'.split())
    return False
def install(dest):
    verify()
    paths=[]
    with zipfile.ZipFile(DEPS/'python-3.14.11-amd64.zip') as z:
        for n in z.namelist():
            if allowed(n):
                path=Path(z.extract(n,dest))
                paths.append(sha(path)+'  '+n)
    (dest/'python314._pth').write_text('.\nDLLs\nLib\n..\n',encoding='ascii')
    (dest/'FILES.sha256').write_text('\n'.join(sorted(paths))+'\n',encoding='ascii')
if __name__=='__main__':install(ROOT/'runtime')
