"""Try to LoadLibrary a plugin DLL with a given Krita bin/ dir as the only dependency source."""
import ctypes
import os
import shutil
import sys
import tempfile
from pathlib import Path

dll, krita_bin = sys.argv[1], sys.argv[2]

# LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR makes the DLL's own directory the first
# dependency source, which would let the build directory shadow the installed
# Krita DLLs. Copy the DLL into a fresh empty directory first so the check is
# truly neutral. os._exit() below skips TemporaryDirectory cleanup, so also
# remove leftovers from earlier runs (their DLL locks are gone by now).
for old in Path(tempfile.gettempdir()).glob("clonestamp_loadtest_*"):
    shutil.rmtree(old, ignore_errors=True)
tmp = Path(tempfile.mkdtemp(prefix="clonestamp_loadtest_"))
neutral = tmp / Path(dll).name
shutil.copyfile(dll, neutral)

os.add_dll_directory(krita_bin)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.LoadLibraryExW.restype = ctypes.c_void_p
LOAD_LIBRARY_SEARCH_DEFAULT_DIRS = 0x1000
LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR = 0x100
h = kernel32.LoadLibraryExW(str(neutral), None,
                            LOAD_LIBRARY_SEARCH_DEFAULT_DIRS | LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR)
if h:
    print("LOADED OK")
    kernel32.GetModuleHandleW.restype = ctypes.c_void_p
    for m in ("Qt6Gui.dll", "Qt6Core.dll", "libkritaui.dll"):
        buf = ctypes.create_unicode_buffer(520)
        hm = kernel32.GetModuleHandleW(m)
        kernel32.GetModuleFileNameW(ctypes.c_void_p(hm), buf, 520)
        print("  ", m, "->", buf.value)
else:
    err = ctypes.get_last_error()
    print(f"LOAD FAILED: error {err} ({ctypes.FormatError(err).strip()})")
# os._exit() skips normal interpreter shutdown, which would lose buffered
# output when stdout is a pipe; flush explicitly before exiting.
sys.stdout.flush()
sys.stderr.flush()
os._exit(0 if h else 1)