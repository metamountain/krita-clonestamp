"""Check that every import of a plugin DLL is exported by a Krita install's bin/ DLLs."""
import sys
from pathlib import Path
import pefile

# pefile aborts export-name parsing above 8192 entries ("assuming corrupt"),
# which truncates e.g. Qt6Gui.dll (8602 exports, Qt 6.11) and yields false
# "missing" reports such as _ZTV6QImage. Raise the cap and surface any
# remaining pefile warnings so a truncated parse can never pass unnoticed.
MAX_EXPORTS = 1000000


def load_pe(path):
    return pefile.PE(str(path), fast_load=True, max_symbol_exports=MAX_EXPORTS)


def check_warnings(pe, path):
    for w in pe.get_warnings():
        print(f"WARNING pefile [{Path(path).name}]: {w}", file=sys.stderr)


dll, krita_bin = Path(sys.argv[1]), Path(sys.argv[2])
pe = load_pe(dll)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
check_warnings(pe, dll)
missing_total = 0
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    name = entry.dll.decode()
    target = krita_bin / name
    syms = [i.name.decode() for i in entry.imports if i.name]
    if not target.exists():
        print(f"{name}: not in krita bin (system dll?) imports={len(syms)}")
        continue
    tpe = load_pe(target)
    tpe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
    check_warnings(tpe, target)
    if not hasattr(tpe, "DIRECTORY_ENTRY_EXPORT"):
        print(f"{name}: no export directory, {len(syms)} imports unresolved")
        missing_total += len(syms)
        continue
    exports = {e.name.decode() for e in tpe.DIRECTORY_ENTRY_EXPORT.symbols if e.name}
    missing = [s for s in syms if s not in exports]
    missing_total += len(missing)
    print(f"{name}: {len(syms)} imports, {len(missing)} missing")
    for s in missing[:15]:
        print("   MISSING", s)
print("TOTAL MISSING:", missing_total)
sys.exit(1 if missing_total else 0)