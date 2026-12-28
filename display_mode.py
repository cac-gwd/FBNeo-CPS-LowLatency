"""Local camera comparison, hsf2j only. No display-mode switch."""
from worker import ROOT,window_settings
import ctypes as c
from ctypes import wintypes as wt
import json
user=c.windll.user32
def monitors():
    class Info(c.Structure):
        _fields_=[('size',wt.DWORD),('rect',wt.RECT),('work',wt.RECT),('flags',wt.DWORD),('name',wt.WCHAR*32)]
    devices={}
    @c.WINFUNCTYPE(wt.BOOL,wt.HMONITOR,wt.HDC,c.POINTER(wt.RECT),wt.LPARAM)
    def visit(h,dc,rect,l):
        mi=Info();mi.size=c.sizeof(mi)
        if user.GetMonitorInfoW(h,c.byref(mi)):
            r=mi.rect
            devices[mi.name]=(r.left,r.top,r.right,r.bottom,mi.flags&1)
        return True
    if not user.EnumDisplayMonitors(None,None,visit,0) or not devices:raise RuntimeError('monitor')
    return devices
def setup(opts):
    screens=monitors()
    screen=opts['screen']
    x,y,x2,y2,_=screens[screen]
    extra='\nHorScreen '+screen+'\nbVidCorrectAspect 1\nbVidFullStretch 0\nbVidIntegerScale 0\nbVidMotionBlur 0\nbVidDX9Bilinear 1\nbVidScanlines 0\n'
    # Only move a fresh window when the previous position is on another display.
    pos=dict(s.split() for s in window_settings(ROOT).splitlines() if s.strip())
    if not (x<=int(pos.get('nWindowPosX',x-1))<x2-80 and y<=int(pos.get('nWindowPosY',y-1))<y2-24):
        extra+=f'nWindowPosX {x+24}\nnWindowPosY {y+24}\n'
    return opts['case'] in ('B','D'),extra
def defaults():
    screens=monitors()
    try:
        v=json.loads((ROOT/'scratch/display-choice.json').read_text())
        if v['case'] in ('A','B','C','D') and v['screen'] in screens:return v
    except (ValueError,OSError,KeyError,TypeError):pass
    return dict(case='C',screen=next((s for s,r in screens.items() if r[4]),next(iter(screens))))

def rates():
    """Query active Windows paths (DISPLAYCONFIG_PATH_INFO), no mode changes."""
    import struct
    n=c.c_uint();m=c.c_uint()
    if user.GetDisplayConfigBufferSizes(2,c.byref(n),c.byref(m)):return {}
    paths=c.create_string_buffer(72*n.value)
    modes=c.create_string_buffer(64*m.value)
    if user.QueryDisplayConfig(2,c.byref(n),paths,c.byref(m),modes,None):return {}
    result={}
    for i in range(n.value):
        off=72*i
        num,den=struct.unpack_from('<II',paths,off+48)
        info=c.create_string_buffer(84)
        struct.pack_into('<II',info,0,1,84)
        info[8:20]=paths[off:off+12]
        if den and not user.DisplayConfigGetDeviceInfo(info):
            result[info[20:84].decode('utf-16-le').strip(chr(0))]=num/den
    return result
