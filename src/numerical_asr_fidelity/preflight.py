"""Mechanical engineering checks only. Never imports a native recognizer or a TTS engine."""
from pathlib import Path
import argparse
import json
import platform
import sys
from time import perf_counter,sleep
from .audit import audit_pools
from .design import require
from .resources import cached_record, package_status, sha
from .limits import MEMORY, supervise, Output, reserve
from .stream import replay, check_trace
from .analysis import contrast,summarize
from .design import Family, ARMS
from .slot import parse


class Dummy:
    def __init__(self):
        self.n = 0

    def accept(self, pcm: bytes, rate: int) -> None:
        self.n += 1

    def ready(self) -> bool:
        return self.n==16

    def step(self) -> str:
        self.n = 0
        return "engineering fixture"


def worker(folder: Path, uv_cache: Path|None) -> None:
    repo = Path.cwd()
    pins = json.loads((repo/"configs/pins.json").read_text())
    start = perf_counter()
    audit = audit_pools()
    pool_seconds = perf_counter()-start
    cached = {}
    if uv_cache:
        for name,pin in pins["packages"].items():
            group = uv_cache/"wheels-v6"/"pypi"/name
            wheel = pin["file"][len(name)+1:-4]
            marker = group/wheel
            if marker.is_file():
                root = uv_cache/marker.read_text()
                require(root.resolve().is_relative_to((uv_cache/"archive-v0").resolve()),"cache root")
                cached[name] = cached_record(root)
    output = Output(folder,10_000_000)
    start = perf_counter()
    raw = []
    trace = replay(bytes(7880*32),Dummy,lambda *entry: raw.append(json.dumps(entry)))
    check_trace(trace,126080)
    raw_bytes = "\n".join(raw).encode()
    output.write("fixture.log",raw_bytes)
    replay_seconds = perf_counter()-start
    start = perf_counter()
    fixed = contrast(Family(91,7,3,92),{k:(parse("my answer is ninety two"),False) for k in ARMS})
    diagnostic = summarize(dict.fromkeys(range(-32,0),fixed),True)
    analysis_seconds = perf_counter()-start
    paths = sorted([*Path("src").rglob("*.py"),*Path("tests").rglob("*.py"),
                    Path("configs/pins.json"),Path("configs/windows-cp311.lock"),Path("uv.lock")])
    receipt = dict(scope="engineering only",python=platform.python_version(),packages=package_status(pins),
                   cached=cached,design=audit,pool_seconds=pool_seconds,fixture_packets=len(trace),
                   fixture_log_bytes=len(raw_bytes),fixture_seconds=replay_seconds,
                   scalar_analysis_seconds=analysis_seconds,zero_case=diagnostic,
                   hashes={p.as_posix():sha(p) for p in paths})
    receipt["fixture_log_sha256"] = sha(folder/"fixture.log")
    receipt["supervised_scope"] = "isolated nonstudy engineering checks"
    output.write("validation.json",json.dumps(receipt,indent=2).encode())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker",action="store_true")
    parser.add_argument("--sleep-fixture",action="store_true")
    parser.add_argument("--memory-fixture",action="store_true")
    parser.add_argument("--cache",type=Path)
    parser.add_argument("--receipt",type=Path)
    args = parser.parse_args()
    if args.worker:
        require(sys.stdin.buffer.readline().strip()==b"GO","missing supervisor")
        if args.sleep_fixture:
            sleep(30)
        elif args.memory_fixture:
            try:
                bytearray(200_000_000)
            except MemoryError:
                return
            raise RuntimeError("allocation should have failed")
        else:
            worker(args.receipt,args.cache)
        return
    require(args.receipt is not None and args.receipt.is_absolute(),"absolute external receipt path")
    require(not args.receipt.resolve().is_relative_to(Path.cwd()),"external receipts only")
    args.receipt.mkdir(parents=True,exist_ok=False)
    flags = ("--cache",str(args.cache)) if args.cache else ()
    reserve(args.receipt,wall=120,disk=10_100_000)
    receipt = supervise("numerical_asr_fidelity.preflight",120,MEMORY,
                        ("--worker","--receipt",str(args.receipt),*flags))
    Output(args.receipt,100000).write("supervisor.json",json.dumps(receipt,indent=2).encode())
    print(receipt)


if __name__=="__main__":
    main()
