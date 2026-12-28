"""One observation per trial, outside the timed fight."""
from display_mode import user,monitors
import ctypes as c
from ctypes import wintypes as wt
def check(pid,opts):
    rect=monitors()[opts['screen']][:4]
    areas=[]
    @c.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
    def collect(hwnd,unused):
        p=wt.DWORD();h=wt.HWND(hwnd)
        user.GetWindowThreadProcessId(h,c.byref(p))
        if p.value==pid and user.IsWindowVisible(h):
            a=wt.RECT()
            if user.GetWindowRect(h,c.byref(a)):
                areas.append((a.left,a.top,a.right,a.bottom))
        return True
    user.EnumWindows(collect,0)
    return dict(covered=rect in areas,desired=list(rect),actual=areas[:3])
