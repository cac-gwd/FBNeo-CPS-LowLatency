"""Local dual-client launcher. No Tk root in spawned workers."""
import os,sys,secrets,threading,queue,time
import games
from pathlib import Path
import json,ipaddress
from diagnostics import summary
import live
from pair import pair,mp

MODES=['stick','keyboard','auto','none','idle','low','guard','walk','jump','jab','fire','mix']+['pad'+str(i) for i in range(1,9)]
JA=['通常のアケコン','キーボード','自動・対戦','入力なし','立ち待機','しゃがみガード','ガード','前後移動','ジャンプ攻撃','弱パンチ','波動拳入力','ガード→攻撃']+[f'パッド {i}' for i in range(1,9)]
EN=['Saved stick','Keyboard','Auto fight','No input','Stand','Low block','Block','Walk','Jump attack','Jab','Fireball motion','Block / attack']+[f'Pad {i}' for i in range(1,9)]
def main():
    lib=Path(sys.prefix)/'Library/bin'
    if lib.is_dir():handle=os.add_dll_directory(str(lib))
    import tkinter as tk
    from tkinter import ttk,filedialog
    root=tk.Tk()
    game=games.allowed(os.environ.get('RB_GAME','hsf2j'))
    root.title(f'CPS Rollback Lab   •   {game}   /   localhost')
    root.columnconfigure(0,weight=1)
    frame=ttk.Frame(root,padding=12)
    frame.grid(sticky='ew')
    for col in (1,3):frame.columnconfigure(col,weight=1)
    ja=tk.BooleanVar(value=True)
    role=tk.IntVar(value=int('--2p' in sys.argv))
    dual=tk.BooleanVar(value='--single' not in sys.argv)
    code=tk.StringVar(value=secrets.token_hex(16))
    rom=tk.StringVar(value=os.environ.get('RB_ROM_DIR',''))
    msg=tk.StringVar(value='待機中 / Ready')
    stop=mp.Event()
    updates=mp.Queue()
    busy=False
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
    label(ttk.Label(frame),'ハイパーストリートファイターII 日本版','Hyper Street Fighter II (Japan)',0,0,3)
    ttk.Checkbutton(frame,text='日本語 / EN',variable=ja,command=lambda:refresh()).grid(row=0,column=3)
    dualbox=ttk.Checkbutton(frame,variable=dual)
    label(dualbox,'2画面を同時起動','Launch both peers',1,0,2)
    label(ttk.Radiobutton(frame,variable=role,value=0),'自分 1P・ホスト','1P / Host',1,2)
    label(ttk.Radiobutton(frame,variable=role,value=1),'自分 2P・ゲスト','2P / Guest',1,3)
    mine=field(2,0,'自分の入力','My input',JA)
    other=field(2,2,'相手の入力','Other input',JA,2)
    rtt=field(3,0,'仮想RTT (ms)','Sim RTT (ms)',[0,10,20,50,100,150,200],3)
    delay=field(3,2,'入力ディレイ (F)','Delay (F)',[0,1,2,3],1)
    jitter=field(4,0,'片道変動 ±ms','Jitter ±ms',[0,2,5,8,10,15,25,40])
    loss=field(4,2,'損失 (%)','Loss (%)',[0,1,2,3,5,10])
    burst=field(5,0,'連続損失 (個)','Burst (packets)',[0,2,4,6,8,10,14])
    swap=field(5,2,'順序入替候補 (%)','Reorder (%)',[0,1,3,5,10])
    pause=field(6,0,'通信停止 (ms)','Outage (ms)',[0,50,100,150,200,500])
    hold=field(6,2,'音声保留 (F)','Audio hold (F)',[0,1,2,3])
    volume=field(7,0,'自分の音量 (%)','My volume (%)',[0,2,5,10,15,20,30,50,75,100],3)
    stats=field(7,2,'情報表示','Statistics',['OFF','簡易 / Basic','詳細 / Full'],1)
    label(ttk.Label(frame),'ROMフォルダー','ROM folder',8)
    ttk.Entry(frame,textvariable=rom).grid(row=8,column=1,columnspan=2,sticky='ew')
    ttk.Button(frame,text='…',command=lambda:rom.set(filedialog.askdirectory() or rom.get())).grid(row=8,column=3)
    label(ttk.Label(frame),'単独起動のみ','Single launch only',9)
    port=ttk.Entry(frame,width=10);port.insert(0,'38720');port.grid(row=9,column=1)
    label(ttk.Label(frame),'UDPポート／対戦コード ↓','Port / Room code ↓',9,2,2)
    ttk.Entry(frame,textvariable=code).grid(row=10,column=1,columnspan=2,sticky='ew')
    label(ttk.Button(frame,command=lambda:code.set(secrets.token_hex(16))),'再発行','Generate',10,3)
    diag={}
    profile=tk.StringVar()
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
        for widget,j,e in items:widget.configure(text=j if ja.get() else e)
        for b in (mine,other):
            idx=b.current();b.configure(values=JA if ja.get() else EN);b.current(idx)
    def start():
        nonlocal busy
        if busy:return
        try:
            side=role.get();both=dual.get();d=int(delay.get())
            modes=[MODES[mine.current()],MODES[other.current()]]
            if both and (modes[0]==modes[1] and (modes[0] in ['stick','keyboard'] or modes[0].startswith('pad')) or set(modes)=={'stick','pad1'}):
                msg.set('同じ入力元です / Same device');return
            endpoint='127.0.0.1'
            single=(side,endpoint,int(port.get()),bytes.fromhex(code.get()),d) if not both else None
            if single and (len(single[3])!=16 or not 1024<=single[2]<=65535):raise ValueError()
            cfg=dict(rtt=int(rtt.get()),jitter=int(jitter.get()),loss=int(loss.get()),burst=int(burst.get()),swap=int(swap.get()),pause=int(pause.get()),volume=int(volume.get()),hold=int(hold.get()),stats=stats.current())
            if games.missing_parts(Path(rom.get()),game):raise ValueError()
        except ValueError:
            msg.set('ROMと設定を確認 / Check ROMs and options');return
        os.environ['RB_ROM_DIR']=rom.get()
        if profile.get():os.environ['RB_P1_PROFILE']=profile.get()
        diag.clear()
        diag.update(mode='local',seat=side+1,delay=d,hold=cfg['hold'],state='starting')
        stop.clear();busy=True;go.configure(state='disabled')
        msg.set('起動中 / Starting')
        def task():
            try:
                if both:
                    if smoke:cfg.update(volume=2,stats=0)
                    result=pair(('check-launch'+str(side)) if smoke else 'manual'+str(time.time_ns()),320 if smoke else live.SESSION_FRAMES,d,modes[::-1] if side else modes,cfg,side,stop,updates)
                    diag.update(state='ok' if result['match'] else 'interrupted',peers=[{k:r[k] for k in ('role','frames','fps','checks','rollbacks','maximum','depth','waits','interval','pings','audio','error') if k in r} for r in result['results']])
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
        else:root.destroy()
    go=ttk.Button(frame,command=start)
    label(go,'対戦開始','Start',11,0,2)
    label(ttk.Button(frame,command=stop.set),'切断','Disconnect',11,2,2)
    ttk.Label(frame,textvariable=msg,wraplength=620).grid(row=12,column=0,columnspan=4,pady=8)
    label(ttk.Label(frame),'2画面時は相手側を消音。設定変更は次の対戦から有効。','Dual mode mutes the other side. Settings apply next match.',13,0,4)
    root.protocol('WM_DELETE_WINDOW',close)
    refresh();pump()
    if '--test' in sys.argv:
        ja.set(False);refresh();root.update();assert other.current()==2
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
