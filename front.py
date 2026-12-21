"""Direct match launcher. Tk stays on its main thread; session owns its socket."""
import os,sys,time,threading,queue,json,subprocess,socket,ipaddress
from pathlib import Path
import direct as net,live
from worker import window_settings
from diagnostics import summary
from lobby import MODES, JA, EN
ROOT=Path(__file__).resolve().parent
ERR={
 'port':('ポートは1024～65535で指定してください','Port must be 1024–65535'),
 'family':('IPv4/IPv6と自分のアドレスを確認してください','Check IP family and local address'),
 'address':('有効なIPアドレスを手入力してください','Enter a valid numeric IP address'),
 'expired':('招待期限切れ。再発行し時計を確認してください','Invite expired. Check clocks and reissue.'),
 'invite':('招待を再発行してください','Copy a new invitation'),
 'protocol':('招待形式または通信版が違います','Invitation or protocol mismatch'),
 'hsf2j.zip':('ROMフォルダーに hsf2j.zip がありません','Missing hsf2j.zip in the ROM folder'),
 'hsf2.zip':('親ROM hsf2.zip がありません','Missing parent ROM hsf2.zip'),
 'desync':('同期が一致しないため終了しました','Stopped due to desync'),
 'rom':('hsf2j.zip と hsf2.zip の内容を確認してください','Check hsf2j.zip and hsf2.zip'),
 'game':('ゲームまたは版が違います','Game / revision mismatch'),
 'initial':('ゲーム初期状態が違います','Initial state mismatch'),
 'speed':('速度・サウンド設定が違います','Speed or sound mismatch'),
 'dip':('DIP設定が違います','DIP mismatch'),
 'build':('実行ファイルの版が違います','Binary mismatch'),
 'profile':('1P設定を選ぶか、キーボードでお試しください','Select a P1 profile or try keyboard'),
 'retry':('IP・座席・ディレイを確認し、招待を再発行してください','Confirm IP, seat and delay and reissue'),
 'timeout':('時間切れ。相手の待受・招待・経路・通信許可を確認','Timeout. Check host, invite, route and firewall'),
 'used':('ポート使用中または使用不可','Port in use or not permitted'),
 'cancel':('切断しました','Disconnected'),
 'route':('経路またはインターフェースを確認してください','Check interface and route'),
 'unknown':('接続を終了しました。診断を保存してください','Session ended. Save diagnostics.')}
def reason(e):
    if isinstance(e,ValueError) and 'desync' in str(e):return 'desync'
    if isinstance(e,net.Invalid):return str(e)
    if isinstance(e,(InterruptedError,ConnectionAbortedError)):return 'cancel'
    if isinstance(e,TimeoutError):return 'timeout'
    if isinstance(e,OSError):return 'used' if getattr(e,'winerror',0) in (10048,10013) else 'route'
    if isinstance(e,ValueError) and ('binding' in str(e) or 'profile' in str(e)):return 'profile'
    return 'unknown'

def interfaces():
    # Local enumeration only. Do not resolve external names.
    ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    result={'127.0.0.1':'Loopback','::1':'Loopback'}
    data=subprocess.check_output([ps,'-NoProfile','-NonInteractive','-Command',
        "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);ConvertTo-Json -Compress -InputObject @(Get-NetIPAddress -AddressState Preferred | Select-Object IPAddress,InterfaceAlias)"],
        creationflags=subprocess.CREATE_NO_WINDOW,stderr=subprocess.DEVNULL,timeout=8)
    for item in json.loads(data.decode('utf8')):
        try:ip=net.address(item['IPAddress'])
        except net.Invalid:continue
        result.setdefault(str(ip),item['InterfaceAlias'])
    return result

def main():
    lib=Path(sys.prefix)/'Library/bin'
    if lib.is_dir():handle=os.add_dll_directory(str(lib))
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    root=tk.Tk();root.title('CPS Rollback   •   HSF2J   /   Direct UDP 4')
    wrap=ttk.Frame(root,padding=12);wrap.pack(fill='both',expand=True)
    lang=tk.IntVar(value=0)
    def tr(j,e):return e if lang.get() else j
    labels=[]
    def place(widget,r,c,j,en,n=1):
        labels.append((widget,j,en))
        widget.grid(row=r,column=c,columnspan=n,sticky='ew',padx=4,pady=4)
        return widget
    def button(parent,r,c,j,e,cmd,n=1):return place(ttk.Button(parent,command=cmd),r,c,j,e,n)
    def label(parent,r,c,j,e,n=1):return place(ttk.Label(parent),r,c,j,e,n)
    def choose(parent,r,c,items,i=0):
        w=ttk.Combobox(parent,values=items,state='readonly',width=19)
        w.current(i);w.grid(row=r,column=c,padx=4,pady=4,sticky='ew');return w
    def entry(parent,r,c,v,n=1):
        w=ttk.Entry(parent,textvariable=v,width=20);w.grid(row=r,column=c,columnspan=n,padx=4,sticky='ew');return w
    label(wrap,0,0,'ハイパーストリートファイターII 日本版','Hyper Street Fighter II (Japan)',3)
    ttk.Checkbutton(wrap,text='English',variable=lang,command=lambda:refresh()).grid(row=0,column=3)
    mainpane=ttk.Frame(wrap);mainpane.grid(row=2,column=0,columnspan=4,sticky='ew')
    for i in range(4):wrap.columnconfigure(i,weight=1);mainpane.columnconfigure(i,weight=1)
    note=tk.StringVar(value='hsf2j   •   UDP  /  IPv4 + IPv6')
    diag={};pending=None;events=queue.Queue();stop=threading.Event();busy=False
    allowed={'127.0.0.1':'Loopback','::1':'Loopback'}
    rom=tk.StringVar(value=os.environ.get('RB_ROM_DIR',str(ROOT/'roms')))
    profile=ROOT/'scratch/offline/config/games/hsf2j.ini'
    pro=tk.StringVar(value=os.environ.get('RB_P1_PROFILE',''))
    def bindings():
        if pro.get():os.environ['RB_P1_PROFILE']=pro.get()
        elif profile.is_file() and ((ROOT/'Friend.cmd').exists() or not (Path(rom.get()).parent.parent/'HSF2-play/B/config/games/hsf2j.ini').exists()):
            os.environ['RB_P1_PROFILE']=str(profile)
        else:os.environ.pop('RB_P1_PROFILE',None)
    guest=tk.IntVar();ip=tk.StringVar(value='127.0.0.1');port=tk.StringVar(value='38720')
    here=tk.StringVar(value='127.0.0.1')
    def notify(kind):note.set(tr(*ERR.get(kind,ERR['unknown'])))
    def local():
        if busy:return
        bindings()
        os.environ['RB_ROM_DIR']=rom.get()
        subprocess.Popen([sys.executable,'-B','-X','utf8',str(ROOT/'lobby.py'),'--local'],cwd=ROOT)
    def romdir():
        folder=Path(rom.get()).resolve()
        for n in ('hsf2j.zip','hsf2.zip'):
            if not (folder/n).is_file():raise net.Invalid(n)
        return folder
    def offline():
        if busy:return
        try:
            folder=romdir()
            path=ROOT/'scratch'/'offline'
            (path/'config').mkdir(parents=True,exist_ok=True)
            exe=path/'fbneo64.exe'
            if not exe.exists():os.link(ROOT/'fbneo64.exe',exe)
            if not exe.samefile(ROOT/'fbneo64.exe'):raise net.Invalid('build')
            ini=(ROOT/'cps-low-latency/fbneo64.ini').read_text().replace('roms/',('../../roms/' if folder==(ROOT/'roms').resolve() else folder.as_posix()+'/'))
            ini+=window_settings(ROOT)
            (path/'config/fbneo64.ini').write_text(ini,encoding='utf8')
            subprocess.Popen([exe,'hsf2j','-w'],cwd=path,env=dict(os.environ,FBNEO_D3D11_SAME_RUN_PRESENT='1'))
            note.set(tr('F5で1Pを設定し、ゲーム画面を移動して通常終了。次の対戦に反映します。','Set P1 with F5, position the game window and exit normally to save.'))
        except Exception as e:notify(reason(e))
    def settings(visible):
        if busy:return
        for w in peer_fields:
            if visible:w.grid_remove()
            else:w.grid()
        if visible:
            note.set(tr('入力・音量・ROMを設定したら「オンライン対戦」で戻ります。','Select Online to return to the match screen.'))
            folderbox.focus_set()
        else:note.set(tr('接続先を確認してから対戦を開始してください。','Verify the endpoint before starting.'))
    button(wrap,1,0,'オフライン・F5ボタン設定','Offline / F5 buttons',offline)
    button(wrap,1,1,'オンライン対戦','Online',lambda:settings(False))
    button(wrap,1,2,'ローカル対戦検証','Local tests',local)
    button(wrap,1,3,'設定','Settings',lambda:settings(True))
    m=mainpane
    place(ttk.Radiobutton(m,variable=guest,value=0,command=lambda:role()),0,0,'ホスト','Host')
    place(ttk.Radiobutton(m,variable=guest,value=1,command=lambda:role()),0,1,'ゲスト','Guest')
    family=choose(m,0,2,['IPv4','IPv6'])
    button(m,0,3,'自分のIPを一覧取得','List local IPs',lambda:scan())
    label(m,1,0,'自分の接続元IP','Bind address')
    nic=ttk.Combobox(m,width=24,textvariable=here)
    nic.grid(row=1,column=1,columnspan=2,sticky='ew',padx=4)
    alias=tk.StringVar(value='Loopback')
    ttk.Label(m,textvariable=alias,width=19).grid(row=1,column=3)
    label(m,2,0,'ホストIP ／ UDPポート','Host IP / UDP port')
    remote=entry(m,2,1,ip,2);portbox=entry(m,2,3,port)
    label(m,3,0,'自分の座席','My seat')
    seat=choose(m,3,1,['1P','2P'])
    label(m,3,2,'入力ディレイ (F)','Input delay (F)')
    delay=choose(m,3,3,[0,1,2,3],1)
    copy=button(m,4,0,'招待を作成・コピー','Create & copy invite',lambda:make(),2)
    paste=button(m,4,2,'招待を貼り付け','Paste invitation',lambda:read(),2)
    label(m,5,0,'招待にはIPと一時鍵が含まれます。信頼できる相手だけに個別に送り、公開しないでください。','Invites contain your IP and a temporary key. Share only with a trusted friend in private.',4)
    label(m,6,0,'対戦約30分・招待10分1回限り。画面移動はオフラインで。','Play ~30 min. Invite 10 min, one use. Move window offline.',4)
    label(m,7,0,'ROMフォルダー','ROM folder')
    folderbox=entry(m,7,1,rom,2)
    button(m,7,3,'選択','Browse',lambda:rom.set(filedialog.askdirectory() or rom.get()))
    label(m,8,0,'自分の入力','Input device')
    mine=choose(m,8,1,JA)
    button(m,8,2,'1P設定を選ぶ (hsf2j.ini)','Choose P1 profile (hsf2j.ini)',lambda:pro.set(filedialog.askopenfilename(filetypes=[('hsf2j.ini','hsf2j.ini')]) or pro.get()),2)
    label(m,9,0,'音声保留 (F)','Audio hold (F)')
    hold=choose(m,9,1,[0,1,2,3])
    label(m,9,2,'音量 (%)','Volume (%)')
    volume=choose(m,9,3,[0,2,5,10,15,20,30,50,75,100],3)
    label(m,10,0,'対戦中の情報','In-game stats')
    stats=choose(m,10,1,['OFF','簡易 Basic','詳細 Full'],2)
    button(m,10,2,'匿名診断を保存','Save diagnostics',lambda:save(),2)
    go=button(m,11,0,'通信確認 → 対戦開始','Test & play',lambda:start(),2)
    button(m,11,2,'切断・キャンセル','Disconnect / cancel',stop.set,2)
    peer_fields=[v for v in m.winfo_children() if int(v.grid_info()['row'])<7 or int(v.grid_info()['row'])==11]
    qline=tk.StringVar()
    ttk.Label(wrap,textvariable=qline,wraplength=660).grid(row=3,column=0,columnspan=4,pady=5)
    ttk.Label(wrap,textvariable=note,wraplength=660).grid(row=4,column=0,columnspan=4,pady=5)
    def refresh():
        for widget,j,e in labels:widget.configure(text=tr(j,e))
        i=mine.current();mine.configure(values=tr(JA,EN));mine.current(i)
    def options():
        ver=4+2*family.current()
        nic.configure(values=[s for s in allowed if net.address(s).version==ver])
    def role():
        nonlocal pending
        pending=None;seat.current(guest.get())
        copy.configure(state='disabled' if guest.get() else 'normal')
        paste.configure(state='normal' if guest.get() else 'disabled')
    def scan():
        try:allowed.update(interfaces());options()
        except Exception:notify('route')
    def change(*args):
        options()
        here.set('::1' if family.current() else '127.0.0.1');ip.set(here.get())
    family.bind('<<ComboboxSelected>>',change)
    here.trace_add('write',lambda *a:alias.set(allowed.get(here.get(),'' )[:18]))
    def target():return net.endpoint(ip.get().strip(),port.get(),4+2*family.current())
    def check(t):
        if (target()!= (t.ip,t.port) or t.delay!=delay.current() or seat.current()!=t.seat^guest.get()):raise net.Invalid('retry')
        a=net.address(here.get())
        if a.version!=net.address(t.ip).version or a.is_loopback!=net.address(t.ip).is_loopback:raise net.Invalid('family')
        return str(a)
    def make():
        nonlocal pending
        if guest.get() or busy:return
        try:
            t=net.Ticket(*target(),seat.current(),delay.current());check(t)
            if not messagebox.askokcancel('UDP',tr('IPと一時鍵をコピーします。クリップボード履歴と同期に注意してください。','Copy IP and secret? Beware clipboard history and sync.')):return
            root.clipboard_clear();root.clipboard_append(t.export());pending=t
            note.set(tr('招待をコピーしました。まだ待ち受けていません。','Copied. Not listening yet.'))
        except net.Invalid as e:notify(str(e))
    def read():
        nonlocal pending
        if not guest.get() or busy:return
        pending=None
        try:
            t=net.Ticket.read(root.clipboard_get().strip())
            family.current(int(net.address(t.ip).version==6));options()
            if net.address(here.get()).version!=net.address(t.ip).version:here.set('::1' if family.current() else '127.0.0.1')
            ip.set(t.ip);port.set(str(t.port));seat.current(1-t.seat);delay.current(t.delay);pending=t
            note.set(tr('自分の接続元IPを選び、招待内容を確認してください','Select your bind address and verify the invitation.'))
        except net.Invalid as e:notify(str(e))
        except Exception:notify('invite')
    def save():
        if busy or not diag:
            note.set(tr('終了後に保存できます','Save after disconnecting'));return
        record=summary(diag)
        token=record.get('match_id','unmatched')
        f=filedialog.asksaveasfilename(defaultextension='.json',initialfile=f"hsf2j-{token}-P{record.get('seat',0)}.json")
        if f:Path(f).write_text(json.dumps(record,indent=2,allow_nan=False),encoding='utf8')
    lockable=[]
    def start():
        nonlocal busy,pending,lockable
        if busy:return
        try:
            if not pending:raise net.Invalid('invite')
            t=pending.check();addr=check(t);g=guest.get()
            os.environ['RB_ROM_DIR']=str(romdir())
            bindings()
            config=dict(mode=MODES[mine.current()],volume=int(volume.get()),stats=stats.current(),hold=hold.current(),diagnostic=diag)
            if not messagebox.askokcancel('UDP',tr('接続先と役割を確認してください','Confirm endpoint and role')+
                f'\nIPv{family.get()[-1]}   {t.ip}   UDP {t.port}\n'+('Guest' if g else 'Host')+f'   {seat.get()}   {t.delay}F\nBind   {addr}'):return
        except net.Invalid as e:notify(str(e));return
        pending=None;busy=True;go.configure(state='disabled')
        lockable=[w for w in m.winfo_children() if 0<=int(w.grid_info()['row'])<=9 and not isinstance(w,ttk.Label)]
        for w in lockable:w.state(['disabled'])
        stop.clear();qline.set('')
        diag.clear();diag.update(protocol=4,seat=seat.current()+1,family=family.get(),guest=bool(g),hold=config['hold'],delay=t.delay,state='connecting')
        note.set(tr('接続待ち・60秒','Waiting for peer (60 s)'))
        def approve(ip):
            response=queue.Queue(1);events.put(('approval',ip,response))
            deadline=time.monotonic()+45
            while not stop.is_set() and time.monotonic()<deadline:
                try:return response.get(timeout=.1)
                except queue.Empty:pass
            return False
        def report(event,data):
            if data:diag.update(preflight=data)
            if event=='quality':
                response=queue.Queue(1)
                events.put((event,data,response))
                deadline=time.monotonic()+55
                while not stop.is_set() and time.monotonic()<deadline:
                    try:return response.get(timeout=.1)
                    except queue.Empty:pass
                return False
            events.put((event,data))
        def run():
            try:
                live.cancelled=stop.is_set;live.status=events.put
                r=net.session(t,addr,g,approve,report,config)
                diag.update(state='finished',checks=r['checks'],maximum=r['maximum'])
                events.put(('finished',))
            except Exception as e:
                diag['state']=reason(e);events.put(('end',reason(e)))
            finally:events.put(None)
        threading.Thread(target=run).start()
    def pump():
        nonlocal busy
        try:
            while True:
                v=events.get_nowait()
                if v is None:
                    for w in lockable:w.state(['!disabled'])
                    role()
                    note.set(note.get()+tr(' / UDP終了',' / UDP closed'))
                    busy=False;go.configure(state='normal',text=tr('再戦（新しい招待）','Rematch (new invite)'))
                elif isinstance(v,str):note.set(v)
                elif v[0]=='approval':
                    v[2].put(not stop.is_set() and messagebox.askyesno('UDP',tr('接続を承認しますか？','Accept this peer?')+'\n'+v[1]))
                elif v[0]=='testing':note.set(tr('認証成功・通信品質測定中','Authenticated. Measuring quality…'))
                elif v[0]=='quality':
                    x=v[1];level=tr(['非常に良好','良好','対戦可能','不安定','快適な対戦が難しい可能性'],['Excellent','Good','Playable','Unstable','May be difficult'])[x['grade']]
                    qline.set(f"{level}   RTT {x['ms']} ± {x['jitter']} ms   "+tr('往復損失','Round-trip loss')+f" {x['loss']}%   "+tr('入力推奨','Suggested')+f" {x['recommended']}F")
                    v[2].put(not stop.is_set() and messagebox.askyesno('UDP',qline.get()+'\n'+tr('選択中の入力ディレイでゲーム照合・対戦を開始しますか？','Verify game and play with your selected delay?')))
                    note.set(tr('相手の同意待ち・ゲーム照合中','Waiting for peer / verifying game…'))
                elif v[0]=='matched':note.set(tr('ゲーム・設定一致。対戦中','Game and settings match. Playing'))
                elif v[0]=='finished':note.set(tr('対戦終了','Finished'))
                elif v[0]=='end':notify(v[1])
        except queue.Empty:pass
        root.after(100,pump)
    def close():
        stop.set()
        if busy:root.after(200,close)
        else:root.destroy()
    root.protocol('WM_DELETE_WINDOW',close)
    role();options();refresh();pump()
    if '--test' in sys.argv:
        # Exercise actual UI callbacks without touching the user's clipboard.
        import tempfile
        original=rom.get()
        with tempfile.TemporaryDirectory() as tmp:
            rom.set(tmp)
            for expected in ('hsf2j.zip','hsf2.zip'):
                try:romdir()
                except net.Invalid as err:assert str(err)==expected
                else:raise AssertionError('missing ROM check')
                (Path(tmp)/expected).touch()
            assert romdir()==Path(tmp).resolve()
        rom.set(original)
        settings(True);root.update();assert not go.winfo_ismapped()
        settings(False);root.update();assert go.winfo_ismapped()
        clip=[]
        root.clipboard_clear=clip.clear;root.clipboard_append=clip.append;root.clipboard_get=lambda:clip[0]
        messagebox.askokcancel=lambda *a:True
        family.current(1);change();seat.current(1);make()
        guest.set(1);role();read();lang.set(1);refresh();root.update()
        assert target()==('::1',38720) and seat.current()==0 and not busy
        assert pending and pending.delay==1 and mine.current()==0
        clip[0]='file:///not-an-invite';read();assert not pending and not busy
        root.destroy();print('Direct GUI OK')
    else:root.mainloop()
if __name__=='__main__':main()