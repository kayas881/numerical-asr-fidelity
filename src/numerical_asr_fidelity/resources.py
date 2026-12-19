"""Local receipts. No download, installation, synthesis or automatic variant search."""
import ast
import base64
import csv
import hashlib
from importlib import metadata
from pathlib import Path
from .design import require
from .stream import SETTINGS


def sha(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def check_model(folder: Path, spec: dict) -> dict:
    hashes = {}
    for name,entry in spec["model"].items():
        path = folder/name
        require(path.is_file() and path.resolve()==path.absolute() and path.stat().st_size==entry["size"],"missing or mismatched "+name)
        result = hashes[name] = sha(path)
        if name=="tokens.txt":
            blob = path.read_bytes()
            result = hashlib.sha1(f"blob {len(blob)}\0".encode()+blob).hexdigest()
        require(result==entry["digest"],"digest "+name)
    return hashes


def package_status(pins: dict) -> dict:
    found = {}
    for name,pin in pins["packages"].items():
        try:
            actual = metadata.version(name)
        except metadata.PackageNotFoundError:
            actual = None
        found[name] = {"version":actual,"matches":actual==pin["version"]}
    return found


def cached_record(root: Path) -> dict:
    record, = root.glob("*.dist-info/RECORD")
    checked, size, native = 0,0,{}
    with record.open(encoding="utf8",newline="") as f:
        for name,expected,n in csv.reader(f):
            path = root/name
            require(path.resolve().is_relative_to(root.resolve()),"cache escape")
            if path==record:
                continue
            checksum = sha(path)
            encoded = base64.urlsafe_b64encode(bytes.fromhex(checksum)).decode().rstrip("=")
            require(expected=="sha256="+encoded and int(n)==path.stat().st_size,"cached artifact mismatch")
            checked += 1
            size += int(n)
            if path.suffix in {".pyd",".dll"}:
                native[name] = checksum
    result = dict(record_sha256=sha(record),files_checked=checked,checked_bytes=size,native=native)
    source = root/"sherpa_onnx"/"online_recognizer.py"
    if source.is_file():
        node, = [n for n in ast.walk(ast.parse(source.read_text("utf8"))) if isinstance(n,ast.FunctionDef)
                 and n.name=="from_transducer"]
        require(set(SETTINGS)<={a.arg for a in node.args.args},"incompatible recognizer settings")
        result["api_keywords_checked"] = sorted(SETTINGS)
    return result


def synthesis_receipt(exe: Path, dll: Path, data: Path) -> dict:
    for name in ("lang/gmw/en-US","en_dict","phondata","phonindex","phontab","intonations"):
        require((data/name).is_file(),"missing "+name)
    files = {}
    for p in (exe,dll,*sorted(data.rglob("*"))):
        require(p.absolute()==p.resolve(),"redirected resource")
        if p.is_file():
            files[p.relative_to(data).as_posix() if p.is_relative_to(data) else p.name] = sha(p)
    require(exe.is_file() and dll.is_file(),"synthesis binaries")
    return files


def synthesis_args(exe: Path, text: str, trace: bool=False) -> list[str]:
    """Subprocess argument vector only. Use only in an empty, quota-limited scratch directory."""
    require(text.isascii() and text.replace(" ","").isalpha() and text==text.lower(),"plain words")
    return [str(exe),"--path="+str(exe.parent),"-v","en-us","-s","175","-p","50","-a","80","-g","0",
            *(["-q","--ipa=3"] if trace else ["-w","output.wav"]),text]


def initialize(pins: dict, folder: Path):
    """Future worker hook, never called by preflight. Requires a separately qualified runtime."""
    require(all(x["matches"] for x in package_status(pins).values()),"package versions")
    files = check_model(folder,pins)
    require(len(files)==4,"incomplete manifest")
    import sherpa_onnx
    paths = {n.split("-")[0] if n!="tokens.txt" else "tokens":str(folder/n) for n in files}
    return sherpa_onnx.OnlineRecognizer.from_transducer(**paths,**SETTINGS)


def render_stock(exe: Path, text: str, scratch: Path, expected_sha256: str) -> tuple[bytes,str]:
    """Adapter for a verified executable in a future quota-controlled worker."""
    from subprocess import run, PIPE
    require(exe.is_absolute() and sha(exe)==expected_sha256,"engine identity")
    scratch.mkdir(exist_ok=False)
    for trace in (False,True):
        result = run(synthesis_args(exe,text,trace),cwd=scratch,stdout=PIPE,stderr=PIPE,
                     timeout=10,check=True)
        require(not result.stderr.strip(),"engine diagnostic")
    wav = scratch/"output.wav"
    require(wav.stat().st_size<=1_000_000 and 0<len(result.stdout)<=4096,"render size")
    return wav.read_bytes(),result.stdout.decode("utf8").strip()
