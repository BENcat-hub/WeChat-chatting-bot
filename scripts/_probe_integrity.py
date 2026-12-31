import ctypes
import ctypes.wintypes as wt
import sys


def integrity(pid):
    k32 = ctypes.windll.kernel32
    adv = ctypes.windll.advapi32
    k32.OpenProcess.restype = wt.HANDLE
    k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    adv.OpenProcessToken.argtypes = [wt.HANDLE, wt.DWORD, ctypes.POINTER(wt.HANDLE)]
    adv.GetTokenInformation.argtypes = [wt.HANDLE, wt.DWORD, ctypes.c_void_p, wt.DWORD,
                                        ctypes.POINTER(wt.DWORD)]
    adv.GetSidSubAuthorityCount.argtypes = [ctypes.c_void_p]
    adv.GetSidSubAuthorityCount.restype = ctypes.POINTER(ctypes.c_ubyte)
    adv.GetSidSubAuthority.argtypes = [ctypes.c_void_p, wt.DWORD]
    adv.GetSidSubAuthority.restype = ctypes.POINTER(wt.DWORD)
    h = k32.OpenProcess(0x0400, False, pid)
    if not h:
        return "open_failed_%d" % ctypes.GetLastError()
    tok = wt.HANDLE()
    if not adv.OpenProcessToken(h, 0x0008, ctypes.byref(tok)):
        k32.CloseHandle(h)
        return "token_failed_%d" % ctypes.GetLastError()
    try:
        size = wt.DWORD(0)
        adv.GetTokenInformation(tok, 25, None, 0, ctypes.byref(size))
        buf = ctypes.create_string_buffer(size.value)
        if not adv.GetTokenInformation(tok, 25, buf, size.value, ctypes.byref(size)):
            return "info_failed_%d" % ctypes.GetLastError()
        sid = ctypes.cast(buf, ctypes.POINTER(ctypes.c_void_p))[0]
        cnt = adv.GetSidSubAuthorityCount(sid)[0]
        rid = adv.GetSidSubAuthority(sid, cnt - 1)[0]
        names = {0x1000: "Low", 0x2000: "Medium", 0x3000: "High", 0x4000: "System"}
        return names.get(rid, hex(rid))
    finally:
        k32.CloseHandle(tok)
        k32.CloseHandle(h)


print("self", integrity(ctypes.windll.kernel32.GetCurrentProcessId()))
for p in sys.argv[1:]:
    print(p, integrity(int(p)))
