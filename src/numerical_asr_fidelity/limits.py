"""Fail closed for study jobs. Windows supervisor runs the child after a job handshake."""
from dataclasses import dataclass, replace
import ctypes as c
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
from .design import require

# Phase 03B amendment (owner approval of Design E). Cumulative, including all
# earlier charges. Phase 02.5 values: wall 7,200 s, 20 engineering streams,
# 2,560,000 engineering samples, 480 research and 8 control streams sharing
# 3,840 s of audio.
WALL = 14_400
MEMORY = 6_000_000_000
DISK = 3_000_000_000          # cumulative ledger ceiling; see PHASE_03B_REPORT
CEILINGS = {
    # kind: (streams, longest stream in samples, cumulative samples)
    # Phase 03C: +192 streams and +1,536 s added to the samples already used (5,881,280).
    "engineering": (52+192, 8*16000, 5_881_280+1536*16000),
    "control": (24, 8*16000, 24*8*16000),
    "research": (1600, 7880*16, 1600*7880*16),
}


@dataclass(frozen=True)
class Usage:
    wall: float = 0.
    disk: int = 0
    research: int = 0
    controls: int = 0
    samples: int = 0
    engineering: int = 0
    engineering_samples: int = 0
    research_samples: int = 0
    control_samples: int = 0

    def charge(self, *, wall: float=0, disk: int=0, kind: str="", samples: int=0) -> "Usage":
        require(math.isfinite(wall) and wall>=0 and isinstance(disk,int) and isinstance(samples,int) and disk>=0 and samples>=0 and kind in ("","control","research","engineering"),"charge")
        require(self.disk+disk<=DISK and self.wall+wall<=WALL,"wall or storage")
        require((kind=="")== (samples==0) and samples%320==0,"packet accounting")
        if not kind:
            return replace(self,wall=self.wall+wall,disk=self.disk+disk)
        streams,longest,total = CEILINGS[kind]
        count = {"engineering":"engineering","control":"controls","research":"research"}[kind]
        cumulative = {"engineering":"engineering_samples","control":"control_samples","research":"research_samples"}[kind]
        require(getattr(self,count)<streams,kind+" stream cap")
        require(samples<=longest and getattr(self,cumulative)+samples<=total,kind+" audio cap")
        return replace(self,wall=self.wall+wall,disk=self.disk+disk,samples=self.samples+samples*(kind!="engineering"),
                       **{count:getattr(self,count)+1,cumulative:getattr(self,cumulative)+samples})


def reserve(folder: Path, **charges) -> Usage:
    """Single ledger per project. Precharge the full job allowance, even if it crashes."""
    # Exclusive numbered receipts prevent two writers using the same balance.
    entries = sorted(folder.glob("charge-*.json"))
    used = Usage()
    for i,p in enumerate(entries):
        require(p.name==f"charge-{i:04d}.json" and not p.is_symlink(),"ledger sequence")
        used = used.charge(**json.loads(p.read_bytes()))
    charges["disk"] = charges.get("disk",0)+4096
    new = used.charge(**charges)
    path = folder/f"charge-{len(entries):04d}.json"
    with path.open("x",encoding="ascii") as f:
        json.dump(charges,f)
        f.flush()
        os.fsync(f.fileno())
    return new


class Output:
    def __init__(self, root: Path, reserved: int):
        require(0<reserved<=DISK,"reservation")
        self.root,self.left = root.resolve(),reserved

    def write(self, name: str, payload: bytes) -> None:
        require(Path(name).name==name and name not in ("",".","..") and ":" not in name,"path")
        size = ((len(payload)+4095)//4096+1)*4096
        require(size<=self.left,"storage reservation")
        target = self.root/name
        tmp = self.root/(name+".partial")
        require(not target.exists(),"immutable")
        self.left -= size
        with tmp.open("xb") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        # Publish with no replacement, even in a race.
        os.link(tmp,target)
        tmp.unlink()


class Basic(c.Structure):
    _fields_ = list(zip("process_time job_time flags minimum maximum active affinity priority scheduling".split(),
                         [c.c_int64,c.c_int64,c.c_uint32,c.c_size_t,c.c_size_t,c.c_uint32,c.c_size_t,c.c_uint32,c.c_uint32]))


class Extended(c.Structure):
    _fields_ = [("basic",Basic),("io",c.c_uint64*6),("process",c.c_size_t),("job",c.c_size_t),
                ("peak_process",c.c_size_t),("peak_job",c.c_size_t)]


class Members(c.Structure):
    _fields_ = [("assigned",c.c_uint32),("count",c.c_uint32),("ids",c.c_size_t*3)]


class Counters(c.Structure):
    _fields_ = [("size",c.c_uint32),("faults",c.c_uint32),("peak",c.c_size_t),
                ("working",c.c_size_t),("rest",c.c_size_t*6)]


def resident(kernel,handle) -> int:
    members = Members()
    if not kernel.QueryInformationJobObject(handle,3,c.byref(members),c.sizeof(members),None):
        raise c.WinError(c.get_last_error())
    kernel.OpenProcess.restype = c.c_void_p
    total = 0
    for pid in members.ids[:members.count]:
        proc = c.c_void_p(kernel.OpenProcess(0x410,False,pid))
        if not proc.value:
            if c.get_last_error()==87:  # process already exited
                continue
            raise c.WinError(c.get_last_error())
        try:
            info = Counters()
            if not kernel.K32GetProcessMemoryInfo(proc,c.byref(info),c.sizeof(info)):
                raise c.WinError(c.get_last_error())
            total += info.working
        finally:
            kernel.CloseHandle(proc)
    return total


def supervise(module: str, seconds: float, memory: int, args: tuple[str,...]=()) -> dict:
    """Child module must wait for GO on stdin. No study entry point is provided."""
    require(os.name=="nt" and 0<seconds<=WALL and 0<memory<=MEMORY,"limits")
    native = module=="numerical_asr_fidelity.native"
    require(native or module=="numerical_asr_fidelity.preflight","only engineering worker enabled")
    start = time.monotonic()
    kernel = c.WinDLL("kernel32",use_last_error=True)
    kernel.CreateJobObjectW.restype = c.c_void_p
    handle = c.c_void_p(kernel.CreateJobObjectW(None,None))
    if not handle.value:
        raise c.WinError(c.get_last_error())
    child = None
    try:
        info = Extended()
        # Job commit limit, kill on last handle close, allow a venv redirector, worker and one synthesizer.
        # Working set is separately sampled. A job commit cap alone cannot bound mapped pages.
        info.basic.flags = 0x2000 | 0x200 | 0x8
        info.basic.active,info.job = (3 if native else 2),memory
        if not kernel.SetInformationJobObject(handle,9,c.byref(info),c.sizeof(info)):
            raise c.WinError(c.get_last_error())
        env = dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",
                   CUDA_VISIBLE_DEVICES="",PYTHONDONTWRITEBYTECODE="1")
        command = [sys.executable,"-B","-m",module,*args]
        if native:
            env.pop("ESPEAK_DATA_PATH",None)
            env["TEMP"] = env["TMP"] = str(Path(args[0])/"scratch")
            command = [sys.executable,"-I","-B",str(Path(__file__).parents[2]/"tools/qualify.py"),"--worker",*args]
        child = subprocess.Popen(command,stdin=subprocess.PIPE,env=env)
        if not kernel.AssignProcessToJobObject(handle,c.c_void_p(int(child._handle))):
            raise c.WinError(c.get_last_error())
        peak = resident(kernel,handle)
        child.stdin.write(b"GO\n")
        child.stdin.close()
        samples = 0
        while child.poll() is None:
            samples += 1
            left = seconds-(time.monotonic()-start)
            if left<=0:
                raise subprocess.TimeoutExpired(module,seconds)
            peak = max(peak,resident(kernel,handle))
            require(peak<=memory,"resident memory")
            try:
                child.wait(timeout=min(.025,left))
            except subprocess.TimeoutExpired:
                pass
        if not kernel.QueryInformationJobObject(handle,9,c.byref(info),c.sizeof(info),None):
            raise c.WinError(c.get_last_error())
        require(child.returncode==0,"worker failed")
        elapsed = time.monotonic()-start
        require(elapsed<=seconds,"wall")
        return dict(elapsed=elapsed,polls=samples,sampled_peak_working_set=peak,peak_job_commit=info.peak_job,cap=info.job)
    finally:
        kernel.CloseHandle(handle)
        if child is not None and child.poll() is None:
            child.kill()
            child.wait()
