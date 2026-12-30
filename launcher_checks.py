"""Run from an installed alpha.5 runtime with front.py on its import path. No sockets or games."""
import os,sys,tempfile
from pathlib import Path
import tkinter as tk
from tkinter import filedialog
import front
from worker import import_buttons

def exercise(root):
    v=sys._getframe(1).f_locals
    root.update()
    print('client',root.winfo_width(),root.winfo_height(),'screen',root.winfo_screenwidth(),root.winfo_screenheight())
    for w in v['mainpane'].winfo_children():
        assert w.winfo_ismapped()
    assert v['go'].winfo_rooty()>v['mainpane'].winfo_rooty()+v['mainpane'].winfo_height()
    assert v['languages'].get()==('English' if phase==0 else '日本語')
    folder=str(tmp/'デスクトップ ROM')
    if phase==0:
        v['languages'].current(1)
        v['languages'].event_generate('<<ComboboxSelected>>')
        v['rom'].set(folder)
        v['volume'].current(0)
        v['volume'].event_generate('<<ComboboxSelected>>')
        root.update()
    assert not v['lang'].get() and v['rom'].get()==folder and v['volume'].get()=='0'
    for en in (0,1,0):
        v['lang'].set(en)
        v['refresh']()
        root.update()
        for w,_,_ in v['labels']:
            if w.winfo_class()=='TButton':
                assert w.winfo_width()>=w.winfo_reqwidth(),(w.cget('text'),w.winfo_width(),w.winfo_reqwidth())
    v['lang'].set(0)
    v['refresh']()
    widgets={j:w for w,j,_ in v['labels']}
    assert '設定' not in widgets and 'オンライン対戦' not in widgets
    toggle=widgets['共通1Pを使う']
    choose=widgets['1P設定を選ぶ (.ini)']
    if phase==0:
        assert not v['shared'].get()
        filedialog.askopenfilename=lambda **kw:''
        toggle.invoke()
        assert not v['shared'].get()
        filedialog.askopenfilename=lambda **kw:str(src)
        choose.invoke()
        assert v['shared'].get()
        src.rename(src.with_suffix('.moved'))
        assert b'P2' not in front.shared_path(tmp).read_bytes()
        bad=tmp/'hsf2j.ini'
        bad.write_bytes((lines[0]+b'\n')*12)
        filedialog.askopenfilename=lambda **kw:str(bad)
        choose.invoke()
        assert v['shared'].get() and b'P1 Start' in front.shared_path(tmp).read_bytes()
    assert v['shared'].get()
    for index,game in enumerate(v['ids']):
        w=v['picker']
        w.current(index)
        w.event_generate('<<ComboboxSelected>>')
        root.update()
        v['bindings']()
        assert v['shared'].get()
        dst=tmp/str(phase)/game
        (dst/'config').mkdir(parents=True)
        assert import_buttons(dst,None,game=game)==12
        assert (dst/'config/games'/(game+'.ini')).read_bytes().splitlines()[1:]==lines
    v['guest'].set(1)
    v['role']()
    root.clipboard_get=lambda:front.net.Ticket('127.0.0.1',38720,0,0,game='hsf2j').export()
    v['read']()
    assert v['game']()=='hsf2j' and v['shared'].get()
    if phase==1:
        toggle.invoke()
        assert not front.shared_on(tmp) and 'RB_P1_PROFILE' not in os.environ
        toggle.invoke()
        assert front.shared_on(tmp)
    for task in root.tk.splitlist(root.tk.call('after','info')):
        root.after_cancel(task)
    v['close']()

if __name__=='__main__':
    tk.Tk.mainloop=exercise
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        front.ROOT=tmp
        src=tmp/'sfiii3nr1.ini'
        keys=['Coin','Start','Up','Down','Left','Right']+[s+' '+t for t in ('Punch','Kick') for s in ('Weak','Medium','Strong')]
        lines=[('input "P1 %s" switch 0x%04X'%(s,0x4080+i)).encode() for i,s in enumerate(keys)]
        src.write_bytes(b'\n'.join(lines)+b'\ninput "P2 Coin" switch 0x4000\n')
        for phase in (0,1):front.main()
        print('17 titles x 2, language switch, profile copy, source moved, bad profile, restart, invite, toggle OK')
