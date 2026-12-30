"""Local dual-client launcher. No Tk root in spawned workers."""
import os,sys,secrets,threading,queue,time
import games,experiment
from preferences import Preferences, VOLUMES, language, flag, index
from worker import rom_path
from pathlib import Path
import json,ipaddress
from diagnostics import summary
import live
from pair import pair,mp

MODES=['stick','keyboard','auto','none','idle','low','guard','walk','jump','jab','fire','mix','pressure']+['pad'+str(i) for i in range(1,9)]
JA=['通常のアケコン','キーボード','自動・対戦','入力なし','立ち待機','しゃがみガード','ガード','前後移動','ジャンプ攻撃','弱パンチ','波動拳入力','ガード→攻撃','攻防・頻繁に切替']+[f'パッド {i}' for i in range(1,9)]
EN=['Saved stick','Keyboard','Auto fight','No input','Stand','Low block','Block','Walk','Jump attack','Jab','Fireball motion','Block / attack','Rapid pressure']+[f'Pad {i}' for i in range(1,9)]
def parse_rtt(text):
    import re
    if not re.fullmatch(r'[0-9]{1,3}(?:[.][0-9]{1,3})?',text.strip()):raise ValueError('RTT')
    n=float(text)
    if not 0<=n<=200:raise ValueError('RTT')
    return int(n) if n.is_integer() else n

def load_rtt(path):
    try:return parse_rtt(path.read_text('ascii'))
    except (OSError,ValueError):return 10

def save_rtt(path,ms):
    path.parent.mkdir(exist_ok=True)
    tmp=path.with_suffix('.'+secrets.token_hex(5))
    tmp.write_text(str(ms),'ascii')
    tmp.replace(path)

def main():
    lib=Path(sys.prefix)/'Library/bin'
    if lib.is_dir():handle=os.add_dll_directory(str(lib))
    import tkinter as tk
    from tkinter import ttk,filedialog
    root=tk.Tk()
    prefs=Preferences(games.ROOT,'local')
    saved=prefs.settings
    game=games.allowed(os.environ.get('RB_GAME') or prefs.game)
    method='alpha.5'
    root.title(f'{method} • CPS Simulation   •   {game}   /   localhost')
    root.columnconfigure(0,weight=1)
    frame=ttk.Frame(root,padding=12)
    frame.grid(sticky='ew')
    for col in (1,3):frame.columnconfigure(col,weight=1)
    ja=tk.BooleanVar(value=not prefs.english)
    role=tk.IntVar(value=int('--2p' in sys.argv))
    dual=tk.BooleanVar(value='--single' not in sys.argv)
    code=tk.StringVar(value=secrets.token_hex(16))
    rom=tk.StringVar(value=prefs.rom)
    msg=tk.StringVar(value='待機中 / Ready')
    stop=mp.Event()
    updates=mp.Queue()
    busy=False
    closed_by_user=False
    def disconnect():
        nonlocal closed_by_user
        closed_by_user=True
        stop.set()
    smoke=os.environ.get("RB_CHECK_LAUNCH")=="1"
    live.status=updates.put;live.cancelled=stop.is_set
    items=[]
    def label(widget,j,e,r,c=0,span=1):
        items.append((widget,j,e));widget.grid(row=r,column=c,columnspan=span,sticky='ew',pady=4,padx=4)
    def field(row,col,j,e,values,index=0):
        label(ttk.Label(frame),j,e,row,col)
        box=ttk.Combobox(frame,width=19,state='readonly',values=values)
        box.current(index)
        box.grid(row=row,column=col+1,sticky='ew',padx=4)
        return box
    choices=list(experiment.CAP)
    title=ttk.Combobox(frame,state='readonly',width=54)
    title.grid(row=0,column=0,columnspan=3,sticky='ew',padx=4)


    title.configure(values=choices);title.current(choices.index(game))
    from video_options import Options
    video=Options(frame,17,lambda:choices[title.current()],ja.get)
    remote=field(14,2,'相手の先行 (F)','Peer RA (F)',[0,1,2])
    def cap(*args):
        v=remote.current()
        remote.configure(values=list(range(experiment.CAP[choices[title.current()]]+1)))
        remote.current(min(v,len(remote['values'])-1))
        video.refresh()
    def on_game(event):
        cap();remote.current(0)
        profile.set('')

    title.bind('<<ComboboxSelected>>',on_game)
    for i in range(3):
        if '--ra'+str(i) in sys.argv and i<=experiment.CAP[game]:video.pick.current(i+1)
    languages=language(frame,ja,lambda:refresh(),inverted=True)
    dualbox=ttk.Checkbutton(frame,variable=dual)
    label(dualbox,'2台分を同時起動','Launch both peers',1,0,2)
    label(ttk.Radiobutton(frame,variable=role,value=0),'自分 1P・ホスト','1P / Host',1,2)
    label(ttk.Radiobutton(frame,variable=role,value=1),'自分 2P・ゲスト','2P / Guest',1,3)
    mine=field(2,0,'自分の入力','My input',JA)
    other=field(2,2,'相手の入力','Other input',JA,(MODES.index('pressure') if '--pressure' in sys.argv else 2))
    rtt=field(3,0,'仮想RTT (ms)','Sim RTT (ms)',[0,5,10,15,20,22,30,50,75,100,150,200],2)
    rttpath=games.ROOT/'scratch/local-rtt.txt'
    rtt.configure(state='normal')
    rtt.set(str(load_rtt(rttpath)))
    delay=field(3,2,'入力ディレイ (F)','Delay (F)',[0,1,2,3],0)
    jitter=field(4,0,'片道変動 ±ms','Jitter ±ms',[0,2,5,8,10,15,25,40])
    loss=field(4,2,'損失 (%)','Loss (%)',[0,1,2,3,5,10])
    burst=field(5,0,'連続損失 (個)','Burst (packets)',[0,2,4,6,8,10,14])
    swap=field(5,2,'順序入替候補 (%)','Reorder (%)',[0,1,3,5,10])
    pause=field(6,0,'通信停止 (ms)','Outage (ms)',[0,50,100,150,200,500])
    hold=field(6,2,'音声保留 (F)','Audio hold (F)',[0,1,2,3])
    volume=field(7,0,'自分の音量 (%)','My volume (%)',VOLUMES,prefs.volume)
    stats=field(7,2,'情報表示','Statistics',['OFF','簡易 / Basic','詳細 / Full'],1)
    label(ttk.Label(frame),'ROMフォルダー','ROM folder',8)
    ttk.Entry(frame,textvariable=rom).grid(row=8,column=1,columnspan=2,sticky='ew')
    ttk.Button(frame,text='…',command=lambda:(rom.set(filedialog.askdirectory() or rom.get()),persist())).grid(row=8,column=3)
    label(ttk.Label(frame),'単独起動のみ','Single launch only',9)
    port=ttk.Entry(frame,width=10);port.insert(0,'38720');port.grid(row=9,column=1)
    label(ttk.Label(frame),'UDPポート／対戦コード ↓','Port / Room code ↓',9,2,2)
    ttk.Entry(frame,textvariable=code).grid(row=10,column=1,columnspan=2,sticky='ew')
    label(ttk.Button(frame,command=lambda:code.set(secrets.token_hex(16))),'再発行','Generate',10,3)
    diag={}
    profile=tk.StringVar(value=os.environ.get('RB_P1_PROFILE',''))
    def choose():
        f=filedialog.askopenfilename(filetypes=[('P1','*.ini')])
        if f:
            profile.set(f)
            msg.set('1P設定を指定 / P1 bindings selected')
    def save():
        if not diag:return
        path=filedialog.asksaveasfilename(defaultextension='.json',initialfile='match-summary.json')
        if path:
            Path(path).write_text(json.dumps(summary(diag),indent=2,allow_nan=False),encoding='utf8')
            msg.set('診断を保存しました / Report saved')
    label(ttk.Button(frame,command=choose),'1P設定を選ぶ（*.ini）','Select P1 profile (*.ini)',16,0,2)
    label(ttk.Button(frame,command=save),'診断を保存（匿名）','Save diagnostics',16,2,2)
    def refresh():
        idx=title.current()
        title.configure(values=[f"{g}   {games.GAMES[g]['Title'] if ja.get() else games.EN[g]}" for g in choices])
        title.current(idx if idx>=0 else choices.index(game))
        cap()
        for widget,j,e in items:widget.configure(text=j if ja.get() else e)
        for b in (mine,other):
            idx=b.current();b.configure(values=JA if ja.get() else EN);b.current(idx)
    def start():
        nonlocal busy,closed_by_user
        if busy:return
        closed_by_user=False
        try:
            selected=choices[title.current()]
            side=role.get();both=dual.get();d=int(delay.get())
            modes=[MODES[mine.current()],MODES[other.current()]]
            if both and (modes[0]==modes[1] and (modes[0] in ['stick','keyboard'] or modes[0].startswith('pad')) or set(modes)=={'stick','pad1'}):
                msg.set('同じ入力元です / Same device');return
            endpoint='127.0.0.1'
            single=(side,endpoint,int(port.get()),bytes.fromhex(code.get()),d) if not both else None
            if single and (len(single[3])!=16 or not 1024<=single[2]<=65535):raise ValueError()
            try:ms=parse_rtt(rtt.get())
            except ValueError:
                msg.set('RTTは0～200ms、小数3桁まで / Enter 0–200 ms, up to 3 decimals')
                rtt.focus_set();return
            cfg=dict(rtt=ms,jitter=int(jitter.get()),loss=int(loss.get()),burst=int(burst.get()),swap=int(swap.get()),pause=int(pause.get()),volume=int(volume.get()),hold=int(hold.get()),stats=stats.current())
            one=both and solo.get() and not (modes[1] in ('stick','keyboard') or modes[1].startswith('pad'))
            ra,view=video.value()
            cfg.update(ra=ra,view='solo' if one else 'both')
            cfg[str(side)]=dict(ra=ra)
            cfg[str(1-side)]=dict(ra=int(remote.get()))
            if one:cfg[str(side)]['view_mode']=view
            elif not both:cfg['view_mode']=view
            elif video.full.get():
                msg.set('全画面は自分の画面だけ表示を選択 / Use single view with a bot for borderless');return
            folder=Path(rom.get().strip().strip(chr(34))).resolve()
            rom_path(folder)
            if games.missing_parts(folder,selected):
                msg.set('ROM不足 / Need ROMs: '+' + '.join(games.archives(selected)));return
            persist()
            rtt.set(str(ms))
            os.environ['RB_GAME']=selected
            root.title(f"{method} • {selected}   P{side+1}   localhost   RA {ra}F / {remote.get()}F   RTT {cfg['rtt']} ms")
        except (ValueError,OSError,games.zipfile.BadZipFile):
            msg.set('ROMと設定を確認 / Check ROMs and options');return
        os.environ['RB_ROM_DIR']=str(folder)
        os.environ.pop('RB_P1_PROFILE',None)
        if profile.get():os.environ['RB_P1_PROFILE']=profile.get()
        diag.clear()
        diag.update(sim_rtt_ms=ms,game=selected,ra=ra,borderless=view['case']=='D',mode='local',seat=side+1,delay=d,hold=cfg['hold'],state='starting')
        stop.clear();busy=True;go.configure(state='disabled')
        msg.set('起動中 / Starting')
        def task():
            try:
                if both:
                    if smoke:cfg.update(volume=2,stats=0)
                    result=pair(('check-launch'+str(side)) if smoke else 'manual'+str(time.time_ns()),320 if smoke else live.SESSION_FRAMES,d,modes[::-1] if side else modes,cfg,side,stop,updates)
                    diag.update(state='ok' if result['match'] else 'interrupted',peers=[{k:r[k] for k in ('role','ra','cadence','frames','fps','checks','rollbacks','maximum','depth','waits','interval','pings','audio','error') if k in r} for r in result['results']])
                    if stop.is_set() and closed_by_user:
                        diag.update(state='interrupted')
                        counters=next((v.get('cadence',{}) for v in result['results'] if v['role']==side),{})
                        updates.put('対戦終了 / Stopped  '+(f"P{side+1}  RB max {counters['deepest']}F  Present >25ms × {counters['above25']}" if counters else ''))
                        return
                    if not result['match']:
                        updates.put('切断 / Stopped   '+' '.join(r.get('error','') for r in result['results']));return
                else:
                    live.session(*single,cfg=dict(cfg,mode=modes[0],diagnostic=diag))
                    diag.update(state='ok')
                updates.put('終了 / Finished')
            except Exception as ex:
                diag.update(state=type(ex).__name__)
                updates.put('切断 / Disconnected  '+type(ex).__name__)
            finally:updates.put(None)
        threading.Thread(target=task).start()
    def pump():
        nonlocal busy
        try:
            while True:
                m=updates.get_nowait()
                if m==None:
                    busy=False;go.configure(state='normal');go.configure(text='再戦' if ja.get() else 'Rematch')
                    if smoke:root.after(50,close)
                else:msg.set(m)
        except queue.Empty:pass
        root.after(150,pump)
    def close():
        stop.set()
        if busy:root.after(250,close)
        else:
            persist()
            root.destroy()
    go=ttk.Button(frame,command=start)
    label(go,'対戦開始','Start',11,0,2)
    label(ttk.Button(frame,command=disconnect),'切断','Disconnect',11,2,2)
    ttk.Label(frame,textvariable=msg,wraplength=620).grid(row=12,column=0,columnspan=4,pady=8)
    solo=tk.BooleanVar(value=flag(saved,'solo',True))
    label(ttk.Checkbutton(frame,variable=solo),'自分の画面だけ表示（自動の相手は消音・裏で動作）','Show my screen only (muted bot runs in background)',13,0,4)
    fields=dict(mine=mine,other=other,remote=remote,delay=delay,jitter=jitter,loss=loss,
                burst=burst,swap=swap,pause=pause,hold=hold,stats=stats)
    def persist(*args):
        if busy or not prefs.enabled:return
        try:
            prefs.save(rom.get(),int(volume.get()),not ja.get(),game=choices[title.current()],
                       solo=solo.get(),**{k:v.current() for k,v in fields.items()})
            try:ms=parse_rtt(rtt.get())
            except ValueError:return
            if ms!=load_rtt(rttpath) or not rttpath.exists():save_rtt(rttpath,ms)
        except (ValueError,OSError):msg.set('設定を保存できません / Could not save settings')
    root.protocol('WM_DELETE_WINDOW',close)
    refresh();pump()
    for k,v in fields.items():
        if k=='other' and '--pressure' in sys.argv:continue
        v.current(index(saved,k,len(v['values']),v.current()))
    root.bind('<<ComboboxSelected>>',persist,add='+')
    if '--cps3' in sys.argv:
        if "--window" in sys.argv:video.full.set(False)
        if "--borderless" in sys.argv:video.full.set(True)
        remote.current(0)
        volume.current(1)
        # Allow a second local session at the same settings without restarting.
        for i in range(2):
            if '--ra'+str(i) in sys.argv:video.pick.current(i+1)
    if '--test' in sys.argv:
        ja.set(False);refresh();root.update();assert other.current()==2
        rtt.delete(0,'end');rtt.insert(0,'10.4');assert parse_rtt(rtt.get())==10.4
        rtt.current(5);assert parse_rtt(rtt.get())==22
        for i,g in enumerate(choices):
            title.current(i);on_game(None)
            assert len(video.pick['values'])==experiment.CAP[g]+2
            if g=='sfiii3nr1':assert remote.current()==0
        root.destroy();print('Local GUI OK')
    else:
        if smoke:root.after(40000,close)
        if '--1p' in sys.argv or '--2p' in sys.argv:root.after(250,start)
        root.mainloop()
if __name__=='__main__':
    if any(a in sys.argv for a in ('--1p','--2p','--single','--local')):
        main()
    else:
        import front
        front.main()
