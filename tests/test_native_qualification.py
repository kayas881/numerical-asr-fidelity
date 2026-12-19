"""Synthetic engineering fixtures only. No model or stimulus access."""
from array import array
import hashlib
import pytest

from numerical_asr_fidelity import audio, limits, native, resources


@pytest.mark.parametrize("text,raw,expected",[
    ("five","fˈa\u200dɪv","faɪv"),
    ("nine","nˈa\u200dɪn","naɪn"),
    ("four","fˈɔː\u200dɹ","fɔɹ"),
    ("eleven","ᵻlˈɛvən","ᵻlɛvən"),
    ("thirteen","θˈɜːtiːn","θɜtin"),
    ("thirty three","θˈɜːɾi θɹˈiː","θɜɾiθɹi"),
    ("my answer is","ma\u200dɪ ˈænsɚɹ ɪz","maɪænsɚɹɪz"),
])
def test_observed_ipa(text,raw,expected):
    assert audio.normalize(raw)==expected
    audio.check_phones({text:raw})


@pytest.mark.parametrize("text,raw",[
    ("five","fa\u200bɪv"),("five","fa\u200cɪv"),("five","fa\u200dɪ"),
    ("eleven","ᵻlɛv"),("thirty three","θɜɾi"),("thirteen","θɜɾi"),
    ("my answer is","maɪænsɚɹ"),("thirty five","θɜɾiθɹi"),("forty","fɔɹɾi"),
])
def test_unknown_or_incomplete_ipa_stays_invalid(text,raw):
    with pytest.raises(ValueError):
        audio.check_phones({text:raw})


def test_primitive_diagnostics_do_not_change_reference_domain():
    audio.check_phones({"forty":"fˈɔː\u200dɹɾi"},primitives=True)
    assert audio.normalize("fˈa_ɪv")==audio.normalize("fˈa\u200dɪv")
    assert audio.normalize("fˈa\u200bɪv")!=audio.normalize("faɪv")
    assert audio.normalize("a\u0361ɪ")==audio.normalize("aɪ")


def test_stock_path_binding(tmp_path):
    cmd = resources.synthesis_args(tmp_path/"espeak-ng.exe","five",True)
    assert cmd[1]=="--path="+str(tmp_path)
    assert cmd[2:6]==["-v","en-us","-s","175"]
    assert "--ipa=3" in cmd


def test_engineering_budget_persistence(tmp_path):
    # Phases 02.5 and 03B used 52 streams / 5,881,280 samples; Phase 03C adds 192 / 1,536 s.
    for i in range(45):
        u = limits.reserve(tmp_path,kind="engineering",samples=8*16000)
    for n in (17280,)*6+(17600,):
        u = limits.reserve(tmp_path,kind="engineering",samples=n)
    assert (u.engineering_samples,u.engineering)==(5881280,52)
    for i in range(192):
        u = limits.reserve(tmp_path,kind="engineering",samples=8*16000)
    assert (u.engineering_samples,u.engineering)==(5881280+1536*16000,244)
    assert (u.samples,u.controls,u.research)==(0,0,0)
    with pytest.raises(ValueError,match="engineering stream cap"):
        limits.reserve(tmp_path,kind="engineering",samples=320)
    with pytest.raises(ValueError,match="engineering audio cap"):
        limits.Usage(engineering=100,engineering_samples=5881280+1536*16000-320).charge(kind="engineering",samples=640)
    assert u.charge(kind="control",samples=320).engineering==244
    assert limits.Usage().charge(disk=3000000000).disk==limits.DISK
    assert limits.MEMORY==6000000000 and limits.WALL==14400
    with pytest.raises(ValueError):
        limits.Usage().charge(kind="engineering",samples=1)
    with pytest.raises(ValueError):
        limits.Usage().charge(kind="engineering",samples=128320)


def test_native_smoke_isolation():
    # Disjoint artificial bytes only. No spoken data or control material.
    d = {w:array("h",[100+i]*3200).tobytes() for i,w in enumerate(native.SPEECH)}
    group = native.smoke_material(d)
    assert len(set(group.values()))==6
    assert group["a"].startswith(group["c"]) and group["b"].startswith(group["c"])
    assert len(group["c"])==3200*32
    assert 2*sum(map(len,group.values()))==85200*32
    assert all("answer" not in s for s in native.SPEECH)
    with pytest.raises(KeyError):
        native.smoke_material({})


def test_install_hash_guard(tmp_path):
    exe = tmp_path/"dummy"
    exe.write_bytes(b"never execute")
    with pytest.raises(ValueError,match="identity"):
        resources.render_stock(exe,"dummy",tmp_path/"out",hashlib.sha256(b"wrong").hexdigest())
    assert not (tmp_path/"out").exists()
