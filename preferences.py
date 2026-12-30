"""Local launcher preferences only. No endpoints, invitations or session data."""
from pathlib import Path
import json, os, secrets, sys
import games

VOLUMES=(0,2,5,10,15,20,30,50,75,100)

def index(values, key, size, default=0):
    x=values.get(key)
    return x if type(x) is int and 0<=x<size else default

def flag(values,key,default=False):
    x=values.get(key)
    return x if type(x) is bool else default

def load(path):
    try:
        if path.stat().st_size<=16384:
            obj=json.loads(path.read_text('utf-8-sig'))
            if isinstance(obj,dict):return obj
    except (ValueError,OSError,RecursionError):pass
    return {}

def atomic(path,values):
    path.parent.mkdir(exist_ok=True)
    tmp=path.with_suffix('.'+secrets.token_hex(8)+'.tmp')
    try:
        tmp.write_text(json.dumps(values,ensure_ascii=False,indent=2),encoding='utf8')
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

class Preferences:
    def __init__(self,base,mode):
        self.dir=base/'scratch'
        self.general=self.dir/'launcher.json'
        self.specific=self.dir/('match.json' if mode=='direct' else 'simulation.json')
        self.enabled='--test' not in sys.argv and os.getenv('RB_CHECK_LAUNCH')!='1'
        self.settings=load(self.specific) if self.enabled else {}
        data=load(self.general) if self.enabled else {}
        self.english=flag(data,'english',True)
        vol=data.get('volume')
        self.volume=VOLUMES.index(vol) if type(vol) is int and vol in VOLUMES else 3
        self.default=base/'roms'
        path=data.get('rom')
        self.rom=path if isinstance(path,str) and path and '\x00' not in path else os.environ.get('RB_ROM_DIR') or str(self.default)
        self.common=self.values(self.rom,VOLUMES[self.volume],self.english)
        self.last=None
        name=self.settings.get('game')
        self.game=name if isinstance(name,str) and name in games.GAMES else 'hsf2j'

    def values(self,rom,volume,english):
        if volume not in VOLUMES:raise ValueError('volume')
        common=dict(volume=volume,english=bool(english))
        path=rom.strip().strip('"')
        if path and Path(path)!=self.default:common['rom']=path
        return common

    def save(self,rom,volume,english,**specific):
        if not self.enabled:return
        common=self.values(rom,volume,english)
        # A second, idle launcher should not revert another window's changes.
        if common!=self.common or not self.general.exists():
            data=load(self.general)
            result={}
            for key in ('rom','english','volume'):
                source=data if data and common.get(key)==self.common.get(key) else common
                if key in source:result[key]=source[key]
            atomic(self.general,result)
            self.common=common
        if specific!=self.last:
            atomic(self.specific,specific)
            self.last=specific

def language(parent,variable,changed,*,inverted=False):
    from tkinter import ttk
    box=ttk.Combobox(parent,values=['English','日本語'],state='readonly',width=12)
    box.current(int(bool(variable.get())==inverted))
    def select(event):
        variable.set(int(box.current()==int(inverted)))
        changed()
    box.bind('<<ComboboxSelected>>',select)
    box.grid(row=0,column=3,sticky='ew',padx=4)
    return box

