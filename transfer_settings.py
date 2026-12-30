"""Import local controller and display data from a previous installation. Never run its files."""
import json, os, re, secrets, time
from pathlib import Path
from preferences import load, VOLUMES
from worker import p1_lines, window_settings, rom_path
from video_options import CAP

def data(path):
    if not path.exists():return None
    if not path.is_file() or path.stat().st_size>1048576:raise ValueError('settings file too large')
    return path.read_bytes()

def merge(current,lines,key,default=b''):
    # Keep local P2, DIP and other settings byte-for-byte.
    todo={key(line):line for line in lines}
    out=[]
    for line in (current if current is not None else default).splitlines(keepends=True):
        k=key(line.strip())
        if k in todo:
            if todo[k] is not None:
                out.append(todo[k]+b'\r\n')
                todo[k]=None
        else:out.append(line)
    if out and not out[-1].endswith(b'\n'):out.append(b'\r\n')
    out.extend(line+b'\r\n' for line in todo.values() if line)
    return b''.join(out)

def button_key(line):
    m=re.match(rb'input[ \t]+"(P1 [^"]+)"',line)
    return m[1] if m else None

class Plan:
    def __init__(self,old,new,monitors):
        if old.samefile(new):raise ValueError('same folder')
        self.base=new/'scratch'
        self.changes={}
        self.invalid=[]
        self.same=0
        self.optional={}
        src=old/'scratch'
        for game in CAP:
            rel=Path('offline/config/games')/(game+'.ini')
            if not (src/rel).is_file():continue
            rows=p1_lines(src/rel)
            if len(rows)!=12 or len(set(map(button_key,rows)))!=12:
                self.invalid.append(game)
                continue
            cur=data(self.base/rel)
            updated=merge(cur,rows,button_key,b'version 0x100003\r\n')
            self.add('buttons',rel,cur,updated)
        rel=Path('common-p1/hsf2j.ini')
        if (src/rel).is_file():
            raw=data(src/rel)
            rows=p1_lines(src/rel)
            header=raw.splitlines()[0] if raw else b''
            if len(rows)==12 and len(set(map(button_key,rows)))==12 and header in (b'// shared=0',b'// shared=1'):
                self.add('shared',rel,data(self.base/rel),header+b'\r\nversion 0x100003\r\n'+b'\r\n'.join(rows)+b'\r\n')
            else:self.invalid.append('shared P1')
        pos=window_settings(old)
        if pos:
            rel=Path('offline/config/fbneo64.ini')
            cur=data(self.base/rel)
            self.add('window',rel,cur,merge(cur,pos.strip().encode('ascii').splitlines(),lambda x:x.split()[0] if x else None))
        for game in ['default',*CAP]:
            rel=Path('display-default.json' if game=='default' else 'view-'+game+'.json')
            v=load(src/rel)
            if not v:continue
            clean={}
            if game!='default' and 'ra' in v:
                ra=v['ra']
                if ra is None or type(ra) is int and 0<=ra<=CAP[game]:clean['ra']=ra
                else:continue
            if 'screen' in v or 'full' in v:
                if type(v.get('full'))!=bool or not isinstance(v.get('screen'),str):continue
                clean.update(full=v['full'],screen=v['screen'] if v['screen'] in monitors else '')
            if clean:
                self.add('view',rel,data(self.base/rel),json.dumps(clean).encode('ascii'))
        v=load(src/'launcher.json')
        if type(v.get('volume')) is int and v['volume'] in VOLUMES:self.optional['volume']=v['volume']
        path=v.get('rom') or str(old/'roms')
        if isinstance(path,str) and re.match(r'^[a-zA-Z]:[\\/]',path) and '\x00' not in path:
            try:
                d=Path(path)
                if d.is_dir() and (v.get('rom') or any((d/(g+'.zip')).is_file() for g in CAP)):
                    rom_path(d)
                    self.optional['rom']=str(d)
            except (OSError,ValueError):pass

    def add(self,group,rel,cur,updated):
        if cur==updated:self.same+=1
        else:self.changes.setdefault(group,[]).append((rel,cur,updated))

    def apply(self,selected):
        import tempfile
        changes=[item for key,items in self.changes.items() if key in selected for item in items]
        backup=self.base/'import-backups'/(time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3))
        self.base.mkdir(parents=True,exist_ok=True)
        replaced=0
        for rel,cur,_ in changes:
            target=self.base/rel
            if target.resolve()!=target.absolute() or data(target)!=cur:raise ValueError('settings changed')
            if cur is not None:
                dest=backup/rel
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as f:f.write(cur)
                replaced+=1
        if self.optional.keys() & selected:
            cur=data(self.base/'launcher.json')
            if cur is not None:
                backup.mkdir(parents=True,exist_ok=True)
                with (backup/'launcher.json').open('xb') as f:f.write(cur)
                replaced+=1
        with tempfile.TemporaryDirectory(dir=self.base) as tmp:
            for rel,cur,updated in changes:
                dest=self.base/rel
                dest.parent.mkdir(parents=True,exist_ok=True)
                stage=Path(tmp)/'import.tmp'
                stage.write_bytes(updated)
                if data(dest)!=cur:raise ValueError('settings changed')
                os.replace(stage,dest)
        return replaced

def choose(parent,plan,tr):
    import tkinter as tk
    from tkinter import ttk
    w=tk.Toplevel(parent)
    w.title(tr('旧版から引き継ぐ項目','Import from a previous version'))
    w.transient(parent)
    w.resizable(False,False)
    box=ttk.Frame(w,padding=16)
    box.pack(fill='both',expand=True)
    def line(s):ttk.Label(box,text=s,wraplength=505).pack(anchor='w',pady=4)
    line(tr('選んだ項目に旧版の設定を使います。旧版は変更しません。','Use the previous settings for the items you select. The old installation stays intact.'))
    names={'buttons':tr('ゲーム別の1Pボタン設定','Per-game P1 bindings'),
           'shared':tr('共通1P設定とオン／オフ','Shared P1 bindings and enabled state'),
           'window':tr('ウィンドウの位置と倍率','Window position and scale'),
           'view':tr('全画面・ウィンドウ、モニタ、先行表示','Fullscreen, monitor and run-ahead')}
    flags={}
    def option(key,text,enabled):
        flags[key]=tk.BooleanVar(w,value=enabled)
        ttk.Checkbutton(box,text=text,variable=flags[key]).pack(anchor='w',pady=3)
    for key,items in plan.changes.items():
        count=sum(cur is not None for _,cur,_ in items)
        option(key,names[key]+tr(f'（{len(items)}件、うち更新{count}件）',f' ({len(items)} files, {count} to replace)'),count==0)
        if key=='buttons':line('    '+', '.join(item[0].stem for item in items))
    if 'rom' in plan.optional:
        option('rom',tr('ROMフォルダーの場所','ROM folder location'),False)
        line(plan.optional['rom'])
    if 'volume' in plan.optional:
        option('volume',tr('起動時の音量','Start volume')+f"  {plan.optional['volume']}%",False)
    if plan.invalid:line(tr('不完全なため対象外  ','Incomplete, skipped  ')+', '.join(plan.invalid))
    if plan.same:line(tr(f'同一の設定 {plan.same}件は変更しません。',f'{plan.same} identical files skipped.'))
    line(tr('既にオフラインを起動した場合も、ボタン設定を選ぶと1Pを更新できます。更新前のファイルは scratch/import-backups に保存します。',
            'Select P1 bindings to replace existing assignments, even after offline play. Previous files are backed up in scratch/import-backups.'))
    selected=set()
    def confirm():
        selected.update(k for k,v in flags.items() if v.get())
        w.destroy()
    row=ttk.Frame(box);row.pack(pady=(10,0),anchor='e')
    ttk.Button(row,text=tr('キャンセル','Cancel'),command=w.destroy).pack(side='left',padx=6)
    ok=ttk.Button(row,text=tr('選択した設定を引き継ぐ','Import selected'),command=confirm)
    ok.pack(side='left')
    def update(*args):ok.configure(state='normal' if any(v.get() for v in flags.values()) else 'disabled')
    for v in flags.values():v.trace_add('write',update)
    update()
    w.bind('<Escape>',lambda e:w.destroy())
    w.update_idletasks()
    x=parent.winfo_rootx()+max(0,(parent.winfo_width()-w.winfo_reqwidth())//2)
    y=parent.winfo_rooty()+max(0,(parent.winfo_height()-w.winfo_reqheight())//2)
    w.geometry(f'+{x}+{y}')
    w.grab_set()
    parent.wait_window(w)
    return selected
