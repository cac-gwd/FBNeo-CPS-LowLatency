"""Read two local process counters without an external Python extension."""
import ctypes as c
from types import SimpleNamespace
k=c.WinDLL('kernel32',use_last_error=True)
k.OpenProcess.restype=c.c_void_p
class Memory(c.Structure):
    _fields_=[('cb',c.c_uint32),('faults',c.c_uint32),('peak',c.c_size_t),('rss',c.c_size_t),('rest',c.c_size_t*6)]
class Process:
    def __init__(self,pid=None):
        self.handle=c.c_void_p(k.OpenProcess(0x1010,0,pid or k.GetCurrentProcessId()))
        if not self.handle:raise c.WinError(c.get_last_error())
    def __del__(self):
        if getattr(self,'handle',None):k.CloseHandle(self.handle)
    def cpu_times(self):
        a,b,s,u=[c.c_uint64() for _ in range(4)]
        if not k.GetProcessTimes(self.handle,c.byref(a),c.byref(b),c.byref(s),c.byref(u)):
            raise c.WinError(c.get_last_error())
        return SimpleNamespace(user=u.value/1e7,system=s.value/1e7)
    def memory_info(self):
        mem=Memory();mem.cb=c.sizeof(mem)
        if not k.K32GetProcessMemoryInfo(self.handle,c.byref(mem),mem.cb):
            raise c.WinError(c.get_last_error())
        return mem
