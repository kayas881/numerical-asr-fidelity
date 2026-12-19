"""Read MSI tables and embedded cabinet only. Do not run installer actions."""
import ctypes as c
import hashlib
import json
import msilib
import os
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1]).resolve(strict=True)
msi = root/"downloads/espeak-ng.msi"
expected = "7f673c709ea5dd579d3b5ebb98688cc575328a6ab7438d2bc405b88cedaeafb9"
if hashlib.sha256(msi.read_bytes()).hexdigest()!=expected:
    raise ValueError("Package differs from qualified download")
db = msilib.OpenDatabase(str(msi),0)


def rows(table):
    view = db.OpenView(f"SELECT * FROM `{table}`")
    view.Execute(None)
    while rec:=view.Fetch():
        yield [rec.GetString(i+1).strip() for i in range(rec.GetFieldCount())]


def unpack_cab():
    lib = c.WinDLL("msi")
    handles = []
    def get(fn,*args):
        h = c.c_uint32()
        if code:=fn(*args,c.byref(h)):
            raise OSError(code)
        handles.append(h)
        return h
    try:
        d = get(lib.MsiOpenDatabaseW,str(msi),None)
        v = get(lib.MsiDatabaseOpenViewW,d,"SELECT `Data` FROM `_Streams` WHERE `Name`='cab1.cab'")
        if lib.MsiViewExecute(v,0):
            raise ValueError("cabinet query")
        record = get(lib.MsiViewFetch,v)
        buf = c.create_string_buffer(12765862)
        n = c.c_uint32(len(buf))
        if lib.MsiRecordReadStream(record,1,buf,c.byref(n)) or buf.raw[:4]!=b"MSCF":
            raise ValueError("cabinet read")
        return buf.raw[:n.value]
    finally:
        for h in handles[::-1]:
            lib.MsiCloseHandle(h)


def component(s):
    name = s.split("|")[-1].strip()
    if not name or name in (".","..") or Path(name).name!=name or ":" in name:
        raise ValueError(s)
    return name


props = dict(rows("Property"))
print(props["ProductVersion"])
# The 1.52.0 release MSI has DisplayVersion 1.51.0 in Microsoft's winget manifest.
# Require the exact MSI hash above and separately verify the runtime itself.
if (props["ProductVersion"],props["ProductCode"])!=("1.51.0","{3DA6DF03-E5CD-4A93-B06F-707484742BAB}"): 
    raise ValueError("unexpected package version")
directories = {i:(parent,s) for i,parent,s in rows("Directory")}
components = {r[0]:r[2] for r in rows("Component")}
scratch = root/"scratch/cab"
scratch.mkdir(exist_ok=True)
cab = root/"scratch/stock.cab"
binary = unpack_cab()
if not cab.exists():
    cab.write_bytes(binary)
if cab.read_bytes()!=binary:
    raise ValueError("cabinet changed")
files = list(rows("File"))
if not list(scratch.iterdir()):
    subprocess.run([str(Path(os.environ["SYSTEMROOT"])/"System32/expand.exe"),"-F:*",str(cab),str(scratch)],
                   capture_output=True,check=True,timeout=45)
target = root/"stock"
target.mkdir(exist_ok=True)
out = {}
for key,group,name,size,*_ in files:
    base = components[group]
    path = Path(component(name))
    while base!="INSTALLDIR":
        base,sub = directories[base]
        path = component(sub)/path
    src = scratch/component(key)
    dst = target/path
    if src.stat().st_size!=int(size) or dst.resolve()!=dst or path.as_posix() in out:
        raise ValueError(path)
    dst.parent.mkdir(exist_ok=True,parents=True)
    if not dst.exists():
        with dst.open("xb") as f:
            f.write(src.read_bytes())
    if dst.read_bytes()!=src.read_bytes():
        raise ValueError("stock mismatch")
    out[path.as_posix()] = hashlib.sha256(dst.read_bytes()).hexdigest()
print("stock",len(out),sum(int(f[3]) for f in files))
with (root/"receipts/stock.json").open("x") as f:
    json.dump(dict(msi_sha256=expected,product=props["ProductVersion"],files=out),f,indent=2)
