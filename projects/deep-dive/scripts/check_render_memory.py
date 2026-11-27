"""Regression check: rendering must not grow memory frame over frame.

Renders the first 4 s of the ascent shot (S24), where the depth readout changes every frame,
and fails if private memory grows by more than LIMIT_MB after warm-up.
usage: check_render_memory.py   (Windows only; reads PrivateUsage via psapi)
"""
import ctypes, ctypes.wintypes as w, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R

LIMIT_MB = 150


class PMC(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("PageFaultCount", w.DWORD)] + [(n, ctypes.c_size_t) for n in (
        "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
        "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage",
        "PrivateUsage")]


k32 = ctypes.WinDLL("kernel32"); k32.GetCurrentProcess.restype = w.HANDLE
psapi = ctypes.WinDLL("psapi"); psapi.GetProcessMemoryInfo.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD]


def private_mb():
    c = PMC(); c.cb = ctypes.sizeof(c)
    psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb)
    return c.PrivateUsage / 2 ** 20


shot = next(s for s in R.SHOTS if s["id"] == "S24")
f0 = int(shot["t"] * R.FPS)
for f in range(f0, f0 + 6):          # warm-up: assets, fonts, static layers
    R.render_frame(f)
base = private_mb()
for f in range(f0 + 6, f0 + 120, 2):
    R.render_frame(f)
grew = private_mb() - base
print(f"memory growth over {(120 - 6) // 2} frames: {grew:.0f} MB (limit {LIMIT_MB} MB)")
sys.exit(0 if grew < LIMIT_MB else 1)
