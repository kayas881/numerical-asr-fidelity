"""Protocol v2 edge rule. Artificial engine-like signals only; no engine or ASR."""
from array import array
from io import BytesIO
from math import pi, sin
import wave
import pytest
from numerical_asr_fidelity import audio, pipeline
from numerical_asr_fidelity.limits import Output

RATE = 22050


def voiced(n=4410, ramp=220, amp=12000, f=200., phase=0.05):
    """Linear fade-in times a tone, like the stock engine's voiced onsets."""
    return [round(amp*min(1.,(i+1)/ramp)*sin(2*pi*f*i/RATE+phase)) for i in range(n)]


def wav(samples):
    buf = BytesIO()
    with wave.open(buf,"wb") as w:
        w.setparams((1,2,RATE,0,"NONE",""))
        w.writeframes(array("h",samples).tobytes())
    return buf.getvalue()


PAUSE = [0]*2205  # engine final pause


def test_engine_native_fast_onset_passes_with_warning():
    pcm = array("h",voiced()+PAUSE)
    report = audio.edges(pcm)
    assert report["onset_warning"] and report["first_db"]>-30
    assert abs(report["first_sample"])<=audio.EDGE_PEAK
    assert len(audio.read_native(wav(list(pcm))))==len(pcm)


def test_quiet_onset_has_no_warning():
    pcm = array("h",[0]*300+voiced()+PAUSE)
    assert not audio.edges(pcm)["onset_warning"]


@pytest.mark.parametrize("cut",[137,248,468,1027])
def test_truncated_onset_fails(cut):
    # Cuts near 6, 11, 21 and 47 ms, a quarter period from a zero crossing.
    # Cuts at a crossing evade this check; see the blind-spot test below.
    s = voiced()
    assert abs(s[cut])>audio.EDGE_PEAK
    with pytest.raises(ValueError,match="onset discontinuity"):
        audio.read_native(wav(s[cut:]+PAUSE))


def test_abrupt_step_onset_fails():
    s = [round(9000*sin(2*pi*200*i/RATE+pi/2)) for i in range(4410)]
    with pytest.raises(ValueError,match="onset discontinuity"):
        audio.read_native(wav(s+PAUSE))


def test_dc_step_onset_fails():
    with pytest.raises(ValueError,match="onset discontinuity"):
        audio.read_native(wav([1500]*400+voiced()+PAUSE))


def test_missing_tail_pause_fails():
    with pytest.raises(ValueError,match="missing final pause"):
        audio.read_native(wav(voiced()))


@pytest.mark.parametrize("last",[3000,1,-1])
def test_any_nonzero_sample_in_final_pause_fails(last):
    with pytest.raises(ValueError,match="missing final pause"):
        audio.read_native(wav(voiced()+PAUSE[:-1]+[last]))


def test_quiet_but_nonzero_tail_fails():
    # A cut inside a quiet fricative tail: low RMS, no engine pause.
    with pytest.raises(ValueError,match="missing final pause"):
        audio.read_native(wav(voiced()+[3,-2]*200))


@pytest.mark.parametrize("bad",[32767,-32768])
def test_clipping_still_fails(bad):
    s = voiced()+PAUSE
    s[2000] = bad
    with pytest.raises(ValueError,match="clipping"):
        audio.read_native(wav(s))


def test_cut_at_zero_crossing_is_a_documented_blind_spot():
    # A few samples lost from a slow ramp stay below the edge level. Only the
    # direct library comparison can reveal that loss outside the engine.
    s = voiced()
    assert abs(s[3])<=audio.EDGE_PEAK
    audio.read_native(wav(s[3:]+PAUSE))


def test_library_mismatch_rejected_before_use(tmp_path):
    whole = voiced()+PAUSE
    blob = wav(whole[3:])           # writer lost three samples
    direct = array("h",whole).tobytes()
    with pytest.raises(ValueError,match="library PCM mismatch"):
        pipeline.segments({"minus"},lambda t:(blob,"maɪnəs"),Output(tmp_path,10**6),lambda t:direct)
    # Original bytes are written before any check, for the failure receipt.
    assert (tmp_path/"native-0.wav").read_bytes()==blob
