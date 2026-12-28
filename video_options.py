"""Local preferences only. No invitation or handshake fields."""
from games import ROOT,GAMES,allowed
import json,os,secrets
from display_mode import monitors,rates
from pathlib import Path
# Experimental ceiling and default are independent of the offline profile.
CAP={g:(1 if v['Board']=='CPS3' else max(1,int(v['Depth']))) for g,v in GAMES.items()}
REC={g:(0 if v['Board']=='CPS3' else 1) for g,v in GAMES.items()}
REC.update(hsf2j=2,sfzj=0)
def read(g,base=ROOT):
    allowed(g)
    path=base/'scratch'/('view-'+g+'.json')
    try:
        if path.stat().st_size>1024:raise ValueError()
        s=json.loads(path.read_text('utf8'))
        if type(s)!=dict:raise ValueError()
    except (ValueError,OSError):s={}
    v=s.get('ra')
    if type(v)!=int or not 0<=v<=CAP[g]:v=None
    return dict(ra=v,full=s.get('full') if type(s.get('full'))==bool else g=='hsf2j',
                screen=s.get('screen') if type(s.get('screen'))==str else '')
def write(g,v,base=ROOT):
    allowed(g)
    d=base/'scratch';d.mkdir(exist_ok=True)
    tmp=d/('screen-'+secrets.token_hex(8)+'.tmp')
    tmp.write_text(json.dumps(v),encoding='utf8')
    os.replace(tmp,d/('view-'+g+'.json'))
def resolve(g,v):
    if v is None:return REC[g]
    if type(v)!=int or not 0<=v<=CAP[g]:raise ValueError('unsupported RA')
    return v
def hint(g,ja):
    if g=='hsf2j':return '2Fは低遅延優先。訂正が気になる場合は1F。' if ja else '2F favors response. Try 1F for fewer corrections.'
    if GAMES[g]['Board']=='CPS3':return '1Fは負荷試験用。2Fは負荷のため対象外。' if ja else '1F for testing only. 2F excluded for frame budget.'
    if g=='sfzj':
        return '1Fでゲージ等の差を確認したため0F推奨。2Fは対象外。' if ja else '0F recommended. HUD differences at 1F. 2F excluded.'
    if CAP[g]<2:
        reason=GAMES[g]['Reason' if ja else 'ReasonEN']
        return ('2F対象外（オフライン試験） '+reason) if ja else '2F excluded (offline tests). '+reason
    return '対戦時の映像訂正を抑えるため1F推奨。2Fは比較用。' if ja else '1F to limit prediction corrections. 2F for comparison.'

class Options:
    def __init__(self,parent,row,game,ja):
        import tkinter as tk
        from tkinter import ttk
        self.game=game;self.ja=ja;self.current=None
        self.box=ttk.Frame(parent)
        self.box.grid(row=row,column=0,columnspan=4,sticky='ew',padx=4)
        self.screens=monitors();hz=rates()
        self.title=ttk.Label(self.box);self.title.grid(row=0,column=0,sticky='w')
        self.pick=ttk.Combobox(self.box,state='readonly',width=22)
        self.pick.grid(row=0,column=1,padx=4,sticky='ew')
        self.full=tk.BooleanVar()
        self.check=ttk.Checkbutton(self.box,variable=self.full,command=self.store)
        self.check.grid(row=0,column=2,padx=5)
        self.display=ttk.Combobox(self.box,state='readonly',width=24,
            values=[f"{s[4:]}  {hz.get(s,'?')}Hz" for s in self.screens])
        self.display.grid(row=0,column=3,sticky='ew')
        self.line=ttk.Label(self.box,wraplength=640)
        self.line.grid(row=1,column=0,columnspan=4,sticky='w',pady=3)
        for c in (1,3):self.box.columnconfigure(c,weight=1)
        for w in (self.pick,self.display):w.bind('<<ComboboxSelected>>',self.store)
        self.refresh()
    def refresh(self):
        g=self.game();ja=self.ja()
        change=g!=self.current
        self.current=g
        idx=self.pick.current()
        self.title.configure(text='先行表示' if ja else 'Run-ahead')
        self.check.configure(text='ボーダーレス' if ja else 'Borderless')
        self.pick.configure(values=[f'推奨設定（{REC[g]}F）' if ja else f'Recommended ({REC[g]}F)']+[f'{d}F' for d in range(CAP[g]+1)])
        if change:
            v=read(g)
            idx=0 if v['ra'] is None else v['ra']+1
            self.full.set(v['full'])
            monitor=v['screen']
            if monitor not in self.screens:monitor=next((s for s,r in self.screens.items() if r[4]),next(iter(self.screens)))
            self.display.current(list(self.screens).index(monitor))
        self.pick.current(idx)
        self.line.configure(text=hint(g,ja))
    def settings(self):
        idx=self.pick.current()
        if idx<0 or self.current!=self.game():raise ValueError('select game again')
        return dict(ra=idx-1 if idx else None,full=self.full.get(),screen=list(self.screens)[self.display.current()])
    def store(self,event=None):
        try:write(self.current,self.settings())
        except OSError:self.line.configure(text='保存できません / Could not save')
    def value(self):
        v=self.settings()
        return resolve(self.current,v['ra']),dict(case='D' if v['full'] else 'C',screen=v['screen'])
