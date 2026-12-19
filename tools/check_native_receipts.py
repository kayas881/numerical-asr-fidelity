"""Read-only verification. No dependency imports, model initialization or inference."""
from pathlib import Path
import hashlib
import json
import sys
import xml.etree.ElementTree as et


def verify(root: Path, ref: str | None = None) -> None:
    """With `ref`, source digests are checked against that Git revision, so the
    Phase 02.5 receipts stay verifiable after later source amendments. Untracked
    generated files (egg-info) are always read from the working copy."""
    def read(path):
        return json.loads(path.read_bytes())

    def sha(path):
        with path.open("rb") as f:
            return hashlib.file_digest(f,"sha256").hexdigest()

    def check(ok, name):
        if not ok:
            raise ValueError(name)

    def stage(k):
        path = root/(root/"receipts"/(k+".ok")).read_text()
        check(path.parent==root and read(path/"supervisor.json")["success"],k)
        return path

    def hashes(folder, entries):
        for name,h in entries.items():
            path = folder/name
            check(path.resolve().is_relative_to(folder.resolve()) and sha(path)==h,name)

    receipts = root/"receipts"
    index = read(receipts/"qualification.json")
    if ref is None:
        hashes(Path.cwd(),index["source"])
    else:
        import subprocess
        tracked = set(subprocess.run(["git","ls-tree","-r","--name-only",ref],capture_output=True,
                                     text=True,check=True).stdout.split())
        for name,h in index["source"].items():
            if name in tracked:
                blob = subprocess.run(["git","show",f"{ref}:{name}"],capture_output=True,check=True).stdout
                check(hashlib.sha256(blob).hexdigest()==h,ref+":"+name)
            else:
                hashes(Path.cwd(),{name:h})
    hashes(root,index["evidence"])
    hashes(root/"archive",read(receipts/"baseline.json")["files"])
    hashes(root/"stock",read(receipts/"stock.json")["files"])
    check(sha(root/"downloads/espeak-ng.msi")=="7f673c709ea5dd579d3b5ebb98688cc575328a6ab7438d2bc405b88cedaeafb9","MSI")
    pins = read(Path("configs/pins.json"))
    for name,ref in pins["model"].items():
        p = root/"model"/name
        h = sha(p)
        if name=="tokens.txt":
            h = hashlib.sha1(f"blob {p.stat().st_size}\0".encode()+p.read_bytes()).hexdigest()
        check(h==ref["digest"] and p.stat().st_size==ref["size"],name)
    for item in pins["packages"].values():
        check(sha(root/"downloads"/item["file"])==item["sha256"],item["file"])
    data = read(stage("audit")/"audit.json")
    check(data["usage"]["engineering"]==12 and data["usage"]["engineering_samples"]==1363200,"allowance")
    check(data["polls"]==4260 and data["steps"]==258,"packet counts")
    tests = et.parse(receipts/"native-tests.xml").find("testsuite")
    check(all(int(tests.get(k))==0 for k in ("failures","errors","skipped")),"tests")
    print("Verified",len(index["source"]),"source digests and",len(index["evidence"]),"receipt and fixture digests.")
    print("Checks passed for model, wheels, stock tree and",tests.get("tests"),"recorded tests. No decoder run.")


if __name__=="__main__":
    verify(Path(sys.argv[1]).resolve(strict=True),sys.argv[2] if len(sys.argv)>2 else None)
