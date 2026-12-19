"""Fetch only pinned resources into isolated storage. Verify existing bytes on every pass."""
import hashlib
import json
import os
from pathlib import Path
import time
from urllib.request import Request, urlopen
from urllib.parse import urlparse
import sys

ROOT = Path(sys.argv[1]).resolve(strict=True)
PINS = json.loads(Path("configs/pins.json").read_bytes())


def response(url):
    res = urlopen(Request(url,headers={"User-Agent":"naf-pinned-resource-fetch/1"}),timeout=45)
    if urlparse(res.url).scheme!="https":
        raise ValueError("unsafe redirect")
    return res


def verify(path,size,digest):
    if path.stat().st_size!=size:
        raise ValueError("size "+path.name)
    data = path.read_bytes()
    h = hashlib.sha256(data).hexdigest()
    identifier = hashlib.sha1(f"blob {size}\0".encode()+data).hexdigest() if path.name.startswith("tokens.txt") else h
    if digest and digest!=identifier:
        raise ValueError("digest "+path.name)
    return h


def fetch(path,url,size,digest):
    if path.resolve()!=path.absolute() or not path.is_relative_to(ROOT):
        raise ValueError("redirect")
    if not path.exists():
        with response(url) as r:
            part = path.with_suffix(path.suffix+".part")
            with part.open("wb") as w:
                remaining = size
                while data:=r.read(min(1024*1024,remaining+1)):
                    remaining -= len(data)
                    if remaining<0:
                        raise ValueError("excess size")
                    w.write(data)
            verify(part,size,digest)
            os.rename(part,path)
    return dict(source=url,bytes=size,expected=digest,sha256=verify(path,size,digest))


def resource(name):
    if name=="espeak-ng.msi":
        m = PINS["synthesis"]
        return fetch(ROOT/"downloads"/name,m["source"].replace("/tag/","/download/")+"/"+name,m["size"],m["sha256"])
    if name in PINS["model"]:
        m = PINS["model"][name]
        return fetch(ROOT/"model"/name,PINS["source"]+"/resolve/"+PINS["revision"]+"/"+name,m["size"],m["digest"])
    p = PINS["packages"][name]
    with response(f"https://pypi.org/pypi/{name}/{p['version']}/json") as r:
        item, = [a for a in json.load(r)["urls"] if a["filename"]==p["file"]]
    if item["digests"]["sha256"]!=p["sha256"] or urlparse(item["url"]).hostname!="files.pythonhosted.org":
        raise ValueError(name)
    return fetch(ROOT/"downloads"/p["file"],item["url"],p["size"],p["sha256"])


if __name__=="__main__":
    start = time.monotonic()
    log = {}
    for name in ["espeak-ng.msi",*PINS["model"],*PINS["packages"]]:
        try:
            log[name] = resource(name)
            print(name,log[name]["bytes"],flush=True)
        except Exception as exc:
            log[name] = {"error":str(exc).split("?")[0][:180]}
            print(name,log[name],flush=True)
    log["seconds"] = time.monotonic()-start
    with (ROOT/"receipts"/f"acquisition-{time.time_ns()}.json").open("x") as out:
        json.dump(log,out,indent=2)
    if any("error" in v for v in log.values() if isinstance(v,dict)):
        sys.exit(1)
