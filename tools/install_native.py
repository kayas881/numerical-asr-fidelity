"""Build the isolated study runtime offline, using only verified local wheels."""
from pathlib import Path
import subprocess
import time
import sys
import json
import hashlib
import os
import venv

root = Path(sys.argv[1]).resolve(strict=True)
began = time.monotonic()
pins = json.loads(Path("configs/pins.json").read_bytes())
for p in pins["packages"].values():
    f = root/"downloads"/p["file"]
    if f.stat().st_size!=p["size"] or hashlib.sha256(f.read_bytes()).hexdigest()!=p["sha256"]:
        raise ValueError(p["file"])
if sys.version_info[:3]!=(3,11,15) or sys.maxsize<2**32:
    raise ValueError("Require CPython 3.11.15 x64")
env = dict(os.environ,UV_CACHE_DIR=str(root/"cache"),TMP=str(root/"scratch"),TEMP=str(root/"scratch"),
           UV_PYTHON_DOWNLOADS="never",UV_OFFLINE="1",UV_NO_PROGRESS="1")
os.environ.update(env)
folder = root/"venv"
folder.mkdir()
venv.EnvBuilder(with_pip=False).create(folder)
python = str(folder/"Scripts/python.exe")
commands = [["uv","pip","install","--python",python,"--offline","--no-index","--only-binary",":all:",
             "--find-links",str(root/"downloads"),"--require-hashes","-r","configs/windows-cp311.lock"],
            ["uv","pip","check","--offline","--python",python]]
log = []
for cmd in commands:
    r = subprocess.run(cmd,capture_output=True,text=True,timeout=110,env=env)
    print(r.stdout,r.stderr)
    log.append(dict(cmd=cmd,stdout=r.stdout,stderr=r.stderr))
    r.check_returncode()
with (root/"receipts/install.json").open("x") as out:
    json.dump(dict(seconds=time.monotonic()-began,log=log),out,indent=2)
