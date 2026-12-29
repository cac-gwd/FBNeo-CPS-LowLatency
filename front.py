"""Direct match launcher. Tk stays on its main thread; session owns its socket."""
import os,sys,time,threading,queue,json,subprocess,socket,ipaddress
from pathlib import Path
import direct as net,live
import games
from worker import window_settings,import_buttons,migrate
from diagnostics import summary
MODES=['stick','keyboard']+['pad'+str(i) for i in range(1,9)]
JA=['通常のアケコン','キーボード']+[f'パッド {i}' for i in range(1,9)]
EN=['Saved stick','Keyboard']+[f'Pad {i}' for i in range(1,9)]
ROOT=Path(__file__).resolve().parent
ERR={
 'port':('ポートは1024～65535で指定してください','Port must be 1024–65535'),
 'family':('IPv4/IPv6と自分のアドレスを確認してください','Check IP family and local address'),
 'address':('有効なIPアドレスを手入力してください','Enter a valid numeric IP address'),
 'expired':('招待期限切れ。再発行し時計を確認してください','Invite expired. Check clocks and reissue.'),
 'invite':('招待を再発行してください','Copy a new invitation'),
 'protocol':('両者ともalpha.4の招待を使用してください','Use alpha.4 on both PCs'),
 'desync':('同期が一致しないため終了しました','Stopped due to desync'),
 'rom':('ROMの不足・内容を確認してください','Check ROM files and contents'),
 'process_exit':('ゲームが予期せず終了しました','Game exited unexpectedly'),
 'local_cancel':('自分の操作で終了しました','Local cancellation'),
 'remote_close':('相手側で接続が終了しました','Peer disconnected'),
 'input_gap':('入力履歴の範囲を超えました','Input history exceeded'),
 'emulator':('エミュレーターの応答・描画エラー','Emulator response / display error'),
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
        "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);ConvertTo-Json -Compress -InputObject @(Get-NetIPConfiguration | Sort-Object @{Expression={if($_.IPv4DefaultGateway -or $_.IPv6DefaultGateway){0}else{1}}},InterfaceIndex | ForEach-Object {Get-NetIPAddress -InterfaceIndex $_.InterfaceIndex -AddressState Preferred -ErrorAction SilentlyContinue | Where-Object {-not $_.SkipAsSource} | Select-Object IPAddress,InterfaceAlias})"],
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
    root=tk.Tk();root.title('CPS Rollback   •   CPS 17   /   Direct UDP 5   /   alpha.4 RC')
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
    prefs=ROOT/'scratch/match.json'
    ids=list(games.GAMES)
    previous='hsf2j';default_delay=0
    try:
        if prefs.stat().st_size<256 and '--test' not in sys.argv:
            p=json.loads(prefs.read_text('utf8'))
            previous=games.allowed(p['game'])
            if type(p['delay']) is int and p['delay'] in range(4):default_delay=p['delay']
    except (OSError,ValueError,TypeError,KeyError):pass
    picker=ttk.Combobox(wrap,state='readonly',width=60,values=ids)
    picker.grid(row=0,column=0,columnspan=3,padx=4,sticky='ew')
    picker.current(ids.index(previous))
    def game():return games.allowed(ids[picker.current()])
    from video_options import Options
    def remember(event=None):
        video.refresh()
        nonlocal pending
        if event:
            pending=None
            if event.widget==picker:pro.set('')
        if '--test' in sys.argv:return
        try:
            prefs.parent.mkdir(exist_ok=True)
            prefs.write_text(json.dumps(dict(game=game(),delay=delay.current())),'utf8')
        except OSError:note.set(tr('設定を保存できません','Could not save settings'))
    picker.bind('<<ComboboxSelected>>',remember)
    ttk.Checkbutton(wrap,text='English',variable=lang,command=lambda:refresh()).grid(row=0,column=3)
    mainpane=ttk.Frame(wrap);mainpane.grid(row=2,column=0,columnspan=4,sticky='ew')
    for i in range(4):wrap.columnconfigure(i,weight=1);mainpane.columnconfigure(i,weight=1)
    note=tk.StringVar(value='CPS   •   UDP  /  IPv4 + IPv6')
    diag={};pending=None;events=queue.Queue();stop=threading.Event();busy=False
    allowed={'127.0.0.1':'Loopback','::1':'Loopback'}
    rom=tk.StringVar(value=os.environ.get('RB_ROM_DIR',str(ROOT/'roms')))
    pro=tk.StringVar(value=os.environ.get('RB_P1_PROFILE',''))
    def bindings():
        if pro.get():os.environ['RB_P1_PROFILE']=pro.get()
        else:os.environ.pop('RB_P1_PROFILE',None)
    guest=tk.IntVar();ip=tk.StringVar(value='127.0.0.1');port=tk.StringVar(value='38720')
    here=tk.StringVar(value='127.0.0.1')
    def notify(kind):
        msg=tr(*ERR.get(kind,ERR['unknown']))
        if kind=='rom':msg+='  '+' + '.join(games.archives(game()))
        note.set(msg)
    def romdir():
        folder=Path(rom.get()).resolve()
        try:absent=games.missing_parts(folder,game())
        except (OSError,games.zipfile.BadZipFile):raise net.Invalid('rom') from None
        if absent:
            if '--test' not in sys.argv:
                messagebox.showerror('ROM',tr('不足または版違い','Missing or wrong revision')+'\n'+' + '.join(games.archives(game()))+'\n'+', '.join(absent[:8])+(' …' if len(absent)>8 else ''))
            raise net.Invalid('rom')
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
            if not (path/'config/games'/(game()+'.ini')).exists():
                bindings()
                import_buttons(path,folder,game=game())
            subprocess.Popen([exe,game(),'-w'],cwd=path,env=dict(os.environ,FBNEO_D3D11_SAME_RUN_PRESENT='1'))
            note.set(tr('F5で1Pを設定し、ゲーム画面を移動して通常終了。次の対戦に反映します。','Set P1 with F5, position the game window and exit normally to save.'))
        except Exception as e:notify(reason(e))
    def transfer():
        if busy:return
        selected=filedialog.askopenfilename(title=tr('旧版の Friend.cmd を選択','Select previous Friend.cmd'),filetypes=[('Friend.cmd','Friend.cmd')])
        if not selected:return
        try:
            count,position=migrate(Path(selected).parent)
            note.set(tr(f'1P {count}項目を取込。位置・倍率の取込 {int(position)}件。既存設定は保持しました。',f'Imported {count} P1 keys, {int(position)} placement profile. Kept existing settings.'))
        except OSError:notify('profile')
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
    button(wrap,1,2,'対戦手順','Quick guide',lambda:messagebox.showinfo('Friend',tr(
        '① ROMを選び、初回はオフラインでF5の1Pを設定して終了。\n② 双方で自分の接続元を確認。ホストが招待を作成し、ゲストが貼り付けます。\n③ 双方で通信確認を押し、ホストが承認。終了後に匿名診断を保存。\n詳細は README-ja.md をご覧ください。',
        'Select ROMs, set P1 offline with F5 and exit. Check local addresses. Host copies the private invite, guest pastes it. Both select Test & play. Host approves. Save diagnostics after play. See README.md.')))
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
    delay=choose(m,3,3,[0,1,2,3],default_delay)
    delay.bind("<<ComboboxSelected>>",remember)
    copy=button(m,4,0,'招待を作成・コピー','Create & copy invite',lambda:make(),2)
    paste=button(m,4,2,'招待を貼り付け','Paste invitation',lambda:read(),2)
    label(m,5,0,'招待にはIPと一時鍵が含まれます。信頼できる相手だけに個別に送り、公開しないでください。','Invites contain your IP and a temporary key. Share only with a trusted friend in private.',4)
    label(m,6,0,'対戦約30分・招待10分1回限り。倍率変更はオフラインで。','Play ~30 min. Invite 10 min, one use. Resize offline.',4)
    label(m,7,0,'ROMフォルダー','ROM folder')
    folderbox=entry(m,7,1,rom,2)
    button(m,7,3,'選択','Browse',lambda:rom.set(filedialog.askdirectory() or rom.get()))
    label(m,8,0,'自分の入力','Input device')
    mine=choose(m,8,1,JA)
    button(m,8,2,'1P設定を選ぶ (.ini)','Choose P1 profile (.ini)',lambda:pro.set(filedialog.askopenfilename(filetypes=[('P1','*.ini')]) or pro.get()),2)
    label(m,9,0,'音声保留 (F)','Audio hold (F)')
    hold=choose(m,9,1,[0,1,2,3])
    label(m,9,2,'音量 (%)','Volume (%)')
    volume=choose(m,9,3,[0,2,5,10,15,20,30,50,75,100],3)
    label(m,10,0,'対戦中の情報','In-game stats')
    stats=choose(m,10,1,['OFF','簡易 Basic','詳細 Full'],2)
    button(m,10,2,'匿名診断を保存','Save diagnostics',lambda:save(),2)
    go=button(m,11,0,'通信確認 → 対戦開始','Test & play',lambda:start(),2)
    button(m,11,2,'切断・キャンセル','Disconnect / cancel',stop.set,2)
    button(m,12,0,'旧版の設定を引き継ぐ（旧 Friend.cmd を選択）','Import settings from previous Friend.cmd',transfer,4)
    autosave=tk.BooleanVar(value=True)
    fullcopy=tk.BooleanVar(value=False)
    place(ttk.Checkbutton(m,variable=autosave),14,0,'終了時に匿名ログ保存','Auto-save local log',2)
    force=place(ttk.Checkbutton(m,variable=fullcopy),14,2,'CPS3 全量保存（診断用）','CPS3 full copy (diagnostic)',2)
    video=Options(m,13,game,lambda:not lang.get())
    peer_fields=[v for v in m.winfo_children() if int(v.grid_info()['row'])<7 or int(v.grid_info()['row'])==11]
    qline=tk.StringVar()
    ttk.Label(wrap,textvariable=qline,wraplength=660).grid(row=3,column=0,columnspan=4,pady=5)
    ttk.Label(wrap,textvariable=note,wraplength=660).grid(row=4,column=0,columnspan=4,pady=5)
    def refresh():
        video.refresh()
        idx=picker.current()
        flags={'internet':tr('実戦済・旧版','WAN (prior)'), 'local':tr('仮対応・ローカル確認','Trial / local'), 'experimental':tr('実験的','Experimental'), 'blocked':tr('使用不可','Blocked'),'untested':tr('未検証','Untested')}
        picker.configure(values=[f"{tr(games.GAMES[g]['Title'],games.EN[g])}  [{g}]  {flags[games.STATUS[g]]}" for g in ids])
        picker.current(idx)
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
        try:
            found=interfaces()
            allowed.update(found);options()
            if net.address(here.get()).is_loopback:
                for ipaddr in found:
                    ipobj=net.address(ipaddr)
                    if ipobj.version==4+2*family.current() and not ipobj.is_loopback:
                        here.set(ipaddr);break
        except Exception:notify('route')
    def change(*args):
        options()
        here.set('::1' if family.current() else '127.0.0.1');ip.set(here.get())
    family.bind('<<ComboboxSelected>>',change)
    here.trace_add('write',lambda *a:alias.set(allowed.get(here.get(),'' )[:18]))
    def target():return net.endpoint(ip.get().strip(),port.get(),4+2*family.current())
    def check(t):
        if t.game!=game():raise net.Invalid('game')
        if (target()!= (t.ip,t.port) or t.delay!=delay.current() or seat.current()!=t.seat^guest.get()):raise net.Invalid('retry')
        a=net.address(here.get())
        if a.version!=net.address(t.ip).version or a.is_loopback!=net.address(t.ip).is_loopback:raise net.Invalid('family')
        return str(a)
    def make():
        nonlocal pending
        if guest.get() or busy:return
        try:
            t=net.Ticket(*target(),seat.current(),delay.current(),game=game());check(t)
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
            if game()!=t.game:pro.set('')
            picker.current(ids.index(t.game))
            ip.set(t.ip);port.set(str(t.port));seat.current(1-t.seat);delay.current(t.delay);pending=t;remember()
            note.set(tr('自分の接続元IPを選び、招待内容を確認してください','Select your bind address and verify the invitation.'))
        except net.Invalid as e:notify(str(e))
        except Exception:notify('invite')
    def save():
        if busy or not diag:
            note.set(tr('終了後に保存できます','Save after disconnecting'));return
        record=summary(diag)
        token=record.get('match_id','unmatched')
        f=filedialog.asksaveasfilename(defaultextension='.json',initialfile=f"{record.get('game','CPS')}-{token}-P{record.get('seat',0)}.json")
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
            ra,view=video.value()
            config=dict(ra=ra,view_mode=view,mode=MODES[mine.current()],volume=int(volume.get()),stats=stats.current(),hold=hold.current(),diagnostic=diag)
            if not messagebox.askokcancel('UDP',tr('接続先と役割を確認してください','Confirm endpoint and role')+
                f'\n{picker.get()}\nIPv{family.get()[-1]}   {t.ip}   UDP {t.port}\n'+('Guest' if g else 'Host')+f'   {seat.get()}   {t.delay}F\nBind   {addr}'):return
        except net.Invalid as e:notify(str(e));return
        os.environ['CPS3_STATE']='base' if fullcopy.get() else 'fast'
        pending=None;busy=True;go.configure(state='disabled')
        lockable=[w for w in m.winfo_children() if 0<=int(w.grid_info()['row'])<=9 and not isinstance(w,ttk.Label)]
        lockable.extend((picker,video.pick,video.check,video.display,video.individual,force))
        for w in lockable:w.state(['disabled'])
        stop.clear();qline.set('')
        diag.clear();diag.update(ra=ra,borderless=view['case']=='D',game=t.game,protocol=5,seat=seat.current()+1,family=family.get(),guest=bool(g),hold=config['hold'],delay=t.delay,state='connecting')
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
                code=diag.get('reason') or reason(e)
                if code=='error':code=reason(e)
                diag['state']=code;events.put(('end',code))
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
                    if autosave.get() and diag.get('match_id') and diag.get('frame'):
                        try:
                            folder=games.ROOT/'Saved-Logs'
                            folder.mkdir(exist_ok=True)
                            with (folder/(diag['match_id']+'-P'+str(diag['seat'])+'.json')).open('x',encoding='utf8') as stream:
                                json.dump(summary(diag),stream)
                            note.set(note.get()+' / Saved-Logs')
                        except OSError:note.set(note.get()+tr(' / 手動保存してください',' / Save manually'))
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
            for expected in ('hsf2j.zip',):
                try:romdir()
                except net.Invalid as err:assert str(err)=='rom'
                else:raise AssertionError('missing ROM check')

        rom.set(original)
        settings(True);root.update();assert not go.winfo_ismapped()
        settings(False);root.update();assert go.winfo_ismapped()
        clip=[]
        root.clipboard_clear=clip.clear;root.clipboard_append=clip.append;root.clipboard_get=lambda:clip[0]
        messagebox.askokcancel=lambda *a:True
        picker.current(ids.index('ssf2xj'))
        family.current(1);change();seat.current(1);make()
        picker.current(0)
        guest.set(1);role();read();lang.set(1);refresh();root.update()
        assert target()==('::1',38720) and seat.current()==0 and not busy
        assert pending and pending.delay==0 and game()=='ssf2xj' and mine.current()==0
        assert video.current=='ssf2xj' and video.value()[0]<=2
        clip[0]='file:///not-an-invite';read();assert not pending and not busy
        root.destroy();print('Direct GUI OK')
    else:root.mainloop()
if __name__=='__main__':main()
