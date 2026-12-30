"""Windows x64 isolated CPS frame worker. No external packages."""
import games as catalog
import os, ctypes as c, mmap, secrets, struct, shutil, subprocess, time, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
K=c.WinDLL("kernel32",use_last_error=True)
K.CreateEventW.restype=c.c_void_p
K.CreateEventW.argtypes=[c.c_void_p,c.c_int,c.c_int,c.c_wchar_p]
K.WaitForSingleObject.argtypes=[c.c_void_p,c.c_uint]
K.SetEvent.argtypes=K.CloseHandle.argtypes=[c.c_void_p]
def rom_path(folder):
    # Pass Unicode directly. Never put user input into a line-oriented INI.
    path=folder.resolve(strict=True).as_posix().rstrip('/')+'/'
    if len(path.encode('utf-16-le'))//2>=228:raise ValueError('ROM path too long')
    return path

def window_settings(root):
    """Carry over only FBNeo's local window placement, never the complete offline INI."""
    import re
    from ctypes import wintypes as wt
    path=root/'scratch/offline/config/fbneo64.ini'
    try:
        with path.open('rb') as src:
            data=src.read(1048577)
    except OSError:
        return ''
    if len(data)>1048576:return ''
    values={}
    for line in data.splitlines():
        m=re.fullmatch(rb'(nWindowPosX|nWindowPosY|nWindowSize)[ \t]+(-?[0-9]{1,6})',line.strip())
        if m:values[m[1]]=int(m[2])
    out=''
    size=values.get(b'nWindowSize')
    if size in (0,1,2,3,4,9999):
        out+='\nnWindowSize %d\n'%size
    x,y=values.get(b'nWindowPosX'),values.get(b'nWindowPosY')
    if x is not None and y is not None and (x,y)!=(-1,-1):
        # A removed monitor or a minimized window must not hide the title bar.
        area=wt.RECT(x+16,y+12,x+96,y+24)
        if c.windll.user32.MonitorFromRect(c.byref(area),0):
            out+='\nnWindowPosX %d\nnWindowPosY %d\n'%(x,y)
    return out

def p1_source(root,game,profile=None):
    if profile is not None:return Path(profile)
    source=root/'scratch/offline/config/games'/(catalog.allowed(game)+'.ini')
    return source if source.is_file() else source.with_name('hsf2j.ini')

def p1_lines(source):
    import re
    if not source.is_file() or source.name.lower() not in {name+'.ini' for name in catalog.GAMES} or source.stat().st_size>1024*1024:return []
    pattern=rb'input[ \t]+"P1 (?:Coin|Start|Up|Down|Left|Right|(?:Weak|Medium|Strong) (?:Punch|Kick))"[ \t]+switch[ \t]+0x[0-9a-fA-F]{1,4}'
    lines=[l.strip() for l in source.read_bytes().splitlines() if re.fullmatch(pattern,l.strip())]
    return lines

def import_buttons(d,rom,mode="stick",game="hsf2j",profile=None):
    # Only import the local player's digital bindings, never machine settings.
    import re
    source=p1_source(ROOT,game,profile if profile is not None else os.environ.get('RB_P1_PROFILE') or None)
    lines=p1_lines(source)
    if mode.startswith("pad"):
        idx=int(mode[3:])-1
        if not 0<=idx<8:raise ValueError("pad index")
        lines=[re.sub(rb"0x[0-9a-fA-F]+$",lambda m:b"0x%04X"%(0x4000+256*idx+(int(m[0],16)&255)),l) for l in lines if 0x4000<=int(l.split()[-1],16)<0x8000]
        if len(lines)!=12:raise ValueError("Need 12 stick bindings")
    if not lines:return 0
    games=d/'config/games'
    games.mkdir(exist_ok=True)
    target=games/(game+'.ini')
    payload=b'version 0x100003\r\n'+b'\r\n'.join(lines)+b'\r\n'
    try:
        with target.open('xb') as out:out.write(payload)
    except FileExistsError:
        if target.stat().st_size!=len(payload) or target.read_bytes()!=payload:raise
    return len(lines)
def migrate(old,root=ROOT):
    """Read only whitelisted fields. Never overwrite existing settings."""
    cfg=root/'scratch/offline/config'
    cfg.mkdir(parents=True,exist_ok=True)
    keys=0
    for g in catalog.GAMES:
        filename=g+'.ini'
        prev=old/'scratch/offline/config/games'/filename
        if not (cfg/'games'/filename).exists() and prev.is_file():
            keys+=import_buttons(cfg.parent,None,game=g,profile=prev)
    placement=window_settings(old)
    saved=False
    if placement and not (cfg/'fbneo64.ini').exists():
        with (cfg/'fbneo64.ini').open('x',encoding='ascii') as out:out.write(placement)
        saved=True
    return keys,saved

class Worker:
 def __init__(self,auto=True,mode=None,volume=None,hold=0,game=None,display=None,hidden=False):
    key=secrets.token_hex(16)
    d=self.d=ROOT/'scratch'/key
    (d/'config').mkdir(parents=True)
    rom=Path(os.environ['RB_ROM_DIR']).resolve(strict=True)
    self.rom=rom
    self.game=catalog.allowed(game or os.environ.get('RB_GAME','hsf2j'))
    if catalog.missing(rom,self.game):raise ValueError('rom')
    ini=(ROOT/'cps-low-latency/fbneo64.ini').read_text().replace('roms/','../../roms/')
    ini+=window_settings(ROOT)
    full=False
    if display:
        from display_mode import setup
        full,extra=setup(display)
        ini+=extra
    (d/'config/fbneo64.ini').write_text(ini+'\nbAutoPause 0\n'+ ('nAudVolume 200\n' if auto else ''),encoding='utf8')
    mode=mode or ("auto" if auto else "stick")
    if mode=="stick" or mode.startswith("pad"):
        if not import_buttons(d,rom,mode,self.game):raise ValueError("Missing local P1 profile")
    if auto:volume=min(2,2 if volume is None else volume)
    if volume is not None and not 0<=volume<=100:raise ValueError('volume')
    os.link(ROOT/'fbneo64.exe',d/'fbneo64.exe')
    (d/'plan.txt').write_text('1\n')
    env=dict(os.environ,RB_ROM_PATH_W=rom_path(rom),FBNEO_TEST_AUDIO_CHECK='1',RB_GAME=self.game,RB_LAB=key,FBNEO_CPS2_QUIET='1',FBNEO_CPS2_TEST_PLAN=str(d/'plan.txt'),FBNEO_D3D11_SAME_RUN_PRESENT='1',FBNEO_RA_PROFILES='0')
    if not auto:
        for k in ('FBNEO_TEST_AUDIO_CHECK','FBNEO_CPS2_QUIET','FBNEO_CPS2_TEST_PLAN'):env.pop(k,None)
    env.pop("RB_VOLUME",None)
    if volume is not None:
        env.update(RB_VOLUME=str(int(volume)),FBNEO_TEST_AUDIO_CHECK="1")
    env.pop("RB_MEASURE_STATE",None)
    if os.environ.get("RB_MEASURE_STATE")=="1":env["RB_MEASURE_STATE"]="1"
    env["RB_HOLD"]=str(int(hold))
    self.buf=mmap.mmap(-1,4096+384*224*4,tagname=key)
    self.q,self.a=(K.CreateEventW(None,0,0,key+i) for i in 'QA')
    env.pop('RA_HIDE_BOT',None)
    if hidden and volume==0:env['RA_HIDE_BOT']='1'
    if display and 'dir' in display:
        env.update(RA_DISPLAY_TRACE='1',FBNEO_D3D11_ALLOW_TEARING='0')
        Path(display['dir'],'worker.txt').write_text(key)
    self.p=subprocess.Popen([d/'fbneo64.exe',self.game]+([] if full else ['-w']),cwd=d,env=env)
    try:
        self.initial=self.read()
        if volume is not None:
            levels=dict(item.split('=') for item in (d/'test-volume.txt').read_text().split())
            actual=float(levels['level' if int(levels['stream']) else 'software'])
            if abs(actual-volume/100)>.0001:raise RuntimeError("volume mismatch")
        if auto:print("worker",self.initial,(d/'test-volume.txt').read_text().strip(),flush=True)
    except:
        self.close()
        raise
 def read(self):
    for _ in range(200):
        if not K.WaitForSingleObject(self.a,100):
            return struct.unpack_from('<7I',self.buf,12)
        if self.p.poll()!=None:break
    raise RuntimeError((self.d,self.p.poll()))
 def cmd(self,op,v=0,skip=0):
    struct.pack_into('<III',self.buf,0,op,v,skip)
    K.SetEvent(self.q)
    if op:return self.read()
 def close(self):
    self.cmd(0)
    try:self.p.wait(4)
    except subprocess.TimeoutExpired:self.p.kill();self.p.wait()
    for h in self.q,self.a:K.CloseHandle(h)
    self.buf.close()
    link=self.d/'fbneo64.exe'
    if link.samefile(ROOT/'fbneo64.exe'):link.unlink()
 def __enter__(self):return self
 def __exit__(self,*exc):self.close()
def controls(f):
 def player(i):
    if 90<=f%1500<96 or 120<=f%1500<126:return 1
    if f<790 or f%1500<240:return (2 if f%16<4 else 0)|(64 if f%13<5 else 0)
    return ((32 if not i else 16) if f%70<45 else (8 if f%70<60 else 0)) | (64<<((f//19+i)%6) if (f+2*i)%7<3 else 0)
 return player(0)|(player(1)<<12)
if __name__=='__main__':
 with Worker() as a:
    for f in range(1,101):s=a.cmd(1,controls(f))
    print(s);a.cmd(2,92)
    for f in range(93,101):t=a.cmd(1,controls(f))
    print(t)
