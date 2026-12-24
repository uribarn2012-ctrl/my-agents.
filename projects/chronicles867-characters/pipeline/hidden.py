"""Runs a program on its own invisible Windows desktop, so that test windows never appear on the screen or take the keyboard.
hidden.py program args...   Output and exit code pass through. The program ends when this script ends."""
import ctypes as C, ctypes.wintypes as W, subprocess, sys, msvcrt
u=C.WinDLL('user32',use_last_error=True);k=C.WinDLL('kernel32',use_last_error=True)
class SI(C.Structure):_fields_=[('cb',W.DWORD),('r',W.LPWSTR),('desk',W.LPWSTR),('title',W.LPWSTR),('x',W.DWORD),('y',W.DWORD),('xs',W.DWORD),('ys',W.DWORD),('xc',W.DWORD),('yc',W.DWORD),('fill',W.DWORD),('flags',W.DWORD),('show',W.WORD),('cb2',W.WORD),('r2',C.c_void_p),('i',W.HANDLE),('o',W.HANDLE),('e',W.HANDLE)]
class PI(C.Structure):_fields_=[('p',W.HANDLE),('t',W.HANDLE),('pid',W.DWORD),('tid',W.DWORD)]
class JB(C.Structure):_fields_=[('a',C.c_int64),('b',C.c_int64),('flags',W.DWORD),('c',C.c_size_t),('d',C.c_size_t),('e',W.DWORD),('f',C.c_size_t),('g',W.DWORD),('h',W.DWORD),('io',C.c_uint64*6),('m',C.c_size_t*4)]
u.CreateDesktopW.restype=W.HANDLE;u.CreateDesktopW.argtypes=[W.LPCWSTR,C.c_void_p,C.c_void_p,W.DWORD,W.DWORD,C.c_void_p]
k.CreateJobObjectW.restype=W.HANDLE;k.CreateJobObjectW.argtypes=[C.c_void_p,W.LPCWSTR];k.SetInformationJobObject.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.DWORD];k.AssignProcessToJobObject.argtypes=[W.HANDLE,W.HANDLE]
k.CreateProcessW.argtypes=[W.LPCWSTR,W.LPWSTR,C.c_void_p,C.c_void_p,W.BOOL,W.DWORD,C.c_void_p,W.LPCWSTR,C.c_void_p,C.c_void_p];k.ResumeThread.argtypes=[W.HANDLE];k.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD];k.GetExitCodeProcess.argtypes=[W.HANDLE,C.c_void_p];k.SetHandleInformation.argtypes=[W.HANDLE,W.DWORD,W.DWORD]
desk=u.CreateDesktopW('figures867',None,None,0,0x10000000,None)
if not desk:sys.exit('no hidden desktop, error %d'%C.get_last_error()) # never fall back to the visible screen
job=k.CreateJobObjectW(None,None);j=JB();j.flags=0x2000;k.SetInformationJobObject(job,9,C.byref(j),C.sizeof(j))
s=SI();s.cb=C.sizeof(s);s.desk='WinSta0\\figures867';s.flags=0x100
for n,f in(('o',sys.stdout),('e',sys.stderr)):h=msvcrt.get_osfhandle(f.fileno());k.SetHandleInformation(h,1,1);setattr(s,n,h)
p=PI();cmd=C.create_unicode_buffer(subprocess.list2cmdline(sys.argv[1:]))
if not k.CreateProcessW(None,cmd,None,None,True,0x4|0x08000000,None,None,C.byref(s),C.byref(p)):sys.exit('start failed, error %d'%C.get_last_error())
k.AssignProcessToJobObject(job,p.p);k.ResumeThread(p.t)
while k.WaitForSingleObject(p.p,200)==258:pass
c=W.DWORD();k.GetExitCodeProcess(p.p,C.byref(c));sys.exit(c.value)
