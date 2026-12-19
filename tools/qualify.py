"""Local supervisor and isolated worker launcher. No research work is exposed."""
from pathlib import Path
import sys
import os
import json
import time
import hashlib

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/"src"))
from numerical_asr_fidelity import limits


def disk(root: Path) -> int:
    total = 0
    for base,_,files in os.walk(root):
        total += 4096
        for name in files:
            size = (Path(base)/name).stat().st_size
            total += 4096*((size+4095)//4096+1)
    return total


def main():
    worker = sys.argv[1]=="--worker"
    root = Path(sys.argv[2 if worker else 1]).resolve(strict=True)
    stage = sys.argv[3 if worker else 2]
    limits.require(stage in ("render","verify","inspect","smoke","bootstrap","audit","lexicon","feasibility","answerslot","controlmaterial","speechsource","contextreach"),"stage")
    limits.require(Path(sys.prefix).resolve()==root/"venv" and sys.flags.isolated,"use pinned venv with -I")
    os.chdir(REPO)
    if worker:
        limits.require(sys.stdin.buffer.readline().strip()==b"GO","supervisor")
        from numerical_asr_fidelity.native import run
        run(root,stage,Path(sys.argv[4]))
        return
    limits.require((root/"ledger/charge-0001.json").is_file(),"missing carried budget")
    cap = {"render":120,"inspect":60,"verify":90,"bootstrap":60,"smoke":240,"audit":60,"lexicon":600,"feasibility":300,"answerslot":300,"controlmaterial":300,"speechsource":1200,"contextreach":600}[stage]
    space = (60000000 if stage=="speechsource" else 30000000 if stage in ("render","smoke","lexicon","feasibility","answerslot","controlmaterial","contextreach") else 5000000)
    limits.require(not (root/"receipts"/(stage+".ok")).exists(),"already completed")
    before = disk(root)
    lock = root/"qualifying.lock"
    with lock.open("x") as f:
        f.write(str(os.getpid()))
    try:
        usage = limits.reserve(root/"ledger",wall=cap,disk=space)
        limits.require(before+space<usage.disk and usage.disk<=limits.DISK,"disk budget")
        if stage=="smoke":
            limits.require(usage.engineering==0,"smoke panel already started")
            for name in ("inspect","verify","bootstrap"):
                limits.require((root/"receipts"/(name+".ok")).is_file(),name+" not completed")
        if stage=="feasibility":
            limits.require(usage.engineering==12,"engineering allowance")
            limits.require((root/"receipts/feasibility-spec.json").is_file(),"unhashed specification")
            for name in ("lexicon",):
                limits.require((root/"receipts"/(name+".ok")).is_file(),name+" not completed")
        if stage=="answerslot":
            limits.require(usage.engineering==20,"engineering allowance")
            limits.require((root/"receipts/answerslot-spec.json").is_file(),"unhashed specification")
            limits.require((root/"receipts/lexicon.ok").is_file(),"lexicon not completed")
        if stage=="speechsource":
            limits.require(usage.engineering==52,"engineering allowance")
            limits.require((root/"receipts/speechsource-spec.json").is_file(),"unhashed specification")
            limits.require((root/"receipts/answerslot.ok").is_file(),"answerslot not completed")
        if stage=="contextreach":
            limits.require(usage.controls==0 and usage.engineering==244,"control allowance")
            limits.require((root/"receipts/contextreach-spec.json").is_file(),"unhashed specification")
            limits.require((root/"receipts/speechsource.ok").is_file(),"speechsource not completed")
        out = root/(stage+"-"+str(time.time_ns()))
        out.mkdir()
        result = {"stage":stage,"before":before,"time_limit":cap,"space_reserved":space}
        t = time.monotonic()
        try:
            result.update(limits.supervise("numerical_asr_fidelity.native",cap,limits.MEMORY,
                                           (str(root),stage,str(out))))
            limits.require(disk(root)-before<=space,"stage quota")
            result["success"] = True
        finally:
            result.update(elapsed_with_checks=time.monotonic()-t,after=disk(root))
            (out/"supervisor.json").write_text(json.dumps(result,indent=2))
            print(out,result,flush=True)
        flag = root/"receipts"/(stage+".ok")
        with flag.open("x") as f:
            f.write(out.name)
    finally:
        lock.unlink()


if __name__=="__main__":
    main()
