"""Run with the alpha.5 local runtime. No actual profiles or network required."""
import json,os,sys,tempfile
from pathlib import Path
import tkinter as tk
from tkinter import filedialog,messagebox
import front,transfer_settings as ts
from worker import import_buttons,p1_lines,p1_source

def add(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(data)

def controls(device):
    keys=['Coin','Start','Up','Down','Left','Right']+[s+' '+t for t in ('Punch','Kick') for s in ('Weak','Medium','Strong')]
    return b''.join(('input  "P1 %s" switch 0x%04X\r\n'%(s,device+i)).encode() for i,s in enumerate(keys))

def test(root):
    v=sys._getframe(1).f_locals
    root.update()
    v['lang'].set(0);v['refresh']()
    v['guest'].set(1);v['role']()
    assert v['seat'].current()==1
    assert v['check_input']() and '割り当てがありません' in v['status'].cget('text')
    filedialog.askopenfilename=lambda **kw:str(old/'Friend.cmd')
    tested=[]
    def click():
        dlg=next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel))
        try:
            frame=dlg.winfo_children()[0]
            options=[x for x in frame.winfo_children() if x.winfo_class()=='TCheckbutton']
            assert not options[0].instate(['selected'])
            for x in options:
                if not x.instate(['selected']):x.invoke()
            tested.append(True)
            frame.winfo_children()[-1].winfo_children()[-1].invoke()
        finally:
            if dlg.winfo_exists():dlg.destroy()
    root.after(350,click)
    v['transfer']()
    assert tested and not v['shared'].get() and v['game']()=='hsf2j'
    assert '引き継ぎ完了' in v['note'].get(),v['note'].get()
    assert v['volume'].get()=='0' and Path(v['rom'].get())==rom
    assert v['check_input']() and '12/12' in v['status'].cget('text')
    assert not v['video'].full.get()
    assert (dst/rel).read_bytes()==stick+keep
    assert (old/rel).read_bytes()==stick
    assert next((dst/'scratch/import-backups').glob('*/offline/config/games/hsf2j.ini')).read_bytes()==keyboard+keep
    assert not ts.Plan(old,dst,[]).changes
    v['bindings']()
    assert not os.environ.get('RB_P1_PROFILE')
    assert p1_source(dst,'sfzj')==dst/rel
    v['picker'].current(v['ids'].index('sfzj'));v['remember']()
    assert 'hsf2j' in v['status'].cget('text')
    (dst/rel).unlink()
    assert not v['check_input']()
    warnings=[]
    messagebox.showwarning=lambda *a,**kw:warnings.append(a)
    root.clipboard_get=lambda:front.net.Ticket('127.0.0.1',38720,0,0,game='hsf2j').export()
    v['read']()
    v['start']()
    assert warnings and not v['busy'] and '2P' in warnings[0][1]
    v['mine'].current(1)
    assert v['check_input']() and 'キーボード' in v['status'].cget('text')
    front.store_shared(old,old/rel)
    plan=ts.Plan(old,dst,[])
    assert 'shared' in plan.changes
    plan.apply({'shared'})
    assert front.shared_on(dst) and not (dst/rel).exists()
    assert len(p1_lines(front.shared_path(dst)))==12
    add(old/rel,stick.splitlines(keepends=True)[0]*12)
    assert 'hsf2j' in ts.Plan(old,dst,[]).invalid
    for task in root.tk.splitlist(root.tk.call('after','info')):root.after_cancel(task)
    v['close']()
    print('PASS import dialog, existing P1 update, backup, P2 and DIP retained, volume, ROM, video, second import, fallback, guest, missing, keyboard, shared, incomplete')
if __name__=='__main__':
    tk.Tk.mainloop=test
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        old=base/'旧 版';dst=base/'新 版';rom=base/'ROM フォルダ';rom.mkdir()
        rel=Path('scratch/offline/config/games/hsf2j.ini')
        stick=controls(0x4080);keyboard=controls(0x20)
        keep=b'input "P2 Coin" switch 0x0030\r\nDIP 0x09\r\n'
        add(old/rel,stick);add(dst/rel,keyboard+keep)
        add(old/'Friend.cmd',b'')
        add(old/'scratch/display-default.json',b'{"full":false,"screen":""}')
        add(old/'scratch/launcher.json',json.dumps(dict(rom=str(rom),volume=0)).encode())
        front.ROOT=dst
        import video_options
        video_options.read.__defaults__=(dst,)
        video_options.common.__defaults__=(dst,)
        front.main()
