"""Phase 03B answer-slot qualification: classification and prespecified verdict.

Evaluator side only. The recognizer never sees any of this. Extraction (slot.timing
or slot.keyword) is blind to the spoken answer and to the context; the context
words are used afterwards, only to classify misattribution.
"""
from math import ceil
from .analysis import attributable
from .design import require
from .slot import _WORDS
from .stream import Packet, check_trace, extractor

HORIZONS = (320, 640, 1280)
NUMBER_TOKENS = {w for k in _WORDS for w in k.split()}


def _words(text: str) -> list[str]:
    return text.lower().replace("-", " ").split()


def classify(packets: list[Packet], onset: int, end: int, spoken: int | None,
             context: tuple[str, ...], method: str) -> dict:
    """Per horizon: extracted slot plus the five separately reported quantities.

    1 position: attributable slot (clean boundary, some post-onset output).
    2 correct: value equals the spoken numeral.
    3 incorrect_attributable: another value, no context numeral in the slot.
    4 missing_or_ambiguous: no value (missing, partial, ambiguous, revised).
    5 misattributed: the slot contains a numeral spoken in the context.
    Negative controls (spoken None): empty, false_numeric (a value was extracted),
    false_number_words (number words but no value) or false_other.
    """
    check_trace(packets, end+20480)
    extract = extractor(packets, onset, method)
    numerals = {w for w in context if all(t in NUMBER_TOKENS for t in w.split())}
    out = {}
    for ms in HORIZONS:
        text = packets[(end+16*ms)//320-1].text
        s = extract(text)
        slot = " ".join(_words(text[s.span[0]:])) if s.span else ""
        padded = f" {slot} "
        carried = any(f" {c} " in padded for c in numerals)
        if spoken is None:
            category = ("empty" if s.state == "missing_value" else
                        "false_numeric" if s.value is not None else
                        "false_number_words" if set(slot.split()) & NUMBER_TOKENS else "false_other")
        else:
            category = ("misattributed" if carried else
                        "correct" if s.value == spoken else
                        "incorrect_attributable" if s.value is not None else "missing_or_ambiguous")
        out[ms] = dict(text=text, slot=slot, state=s.state, value=s.value, extensible=s.extensible,
                       reason=s.reason, category=category, attributable=attributable(s))
    post = [(p.cutoff, p.text) for p in packets if p.cutoff > onset and p.updates]
    snapshot = packets[onset//320-1].text
    first = next((c for c, t in post if t != snapshot), None)
    return dict(horizons=out, snapshot=snapshot, first_change_after_onset=first,
                final=packets[-1].text, onset=onset, end=end)


def verdict(streams: list[dict], criteria: dict) -> dict:
    """Prespecified acceptance (configs/answerslot-03b.json). streams: dicts with
    id, method, answer (None for negatives) and result (from classify)."""
    out = {}
    for method in ("timing", "keyword"):
        rows = [s for s in streams if s["method"] == method]
        present = [s for s in rows if s["answer"] is not None]
        negative = [s for s in rows if s["answer"] is None]
        require(bool(present) and bool(negative), "method streams")
        hz = lambda s, ms: s["result"]["horizons"][ms]
        count = lambda group, ms, cat: sum(hz(s, ms)["category"] == cat for s in group)
        n = len(present)
        q1 = all(count(negative, ms, "false_numeric") == 0 for ms in (640, 1280))
        q2 = all(count(present, ms, "misattributed") == 0 for ms in (640, 1280))
        position = sum(hz(s, 640)["attributable"] for s in present)
        q3 = position >= ceil(criteria["position_share"]*n)
        correct = count(present, 1280, "correct")
        q4 = correct >= ceil(criteria["recognition_share"]*n)
        table = {ms: {cat: count(present if cat in ("correct", "incorrect_attributable", "missing_or_ambiguous",
                                                    "misattributed") else negative, ms, cat)
                      for cat in ("correct", "incorrect_attributable", "missing_or_ambiguous", "misattributed",
                                  "empty", "false_numeric", "false_number_words", "false_other")}
                 for ms in HORIZONS}
        out[method] = dict(present=n, negative=len(negative), position_640=position,
                           position_needed=ceil(criteria["position_share"]*n), correct_1280=correct,
                           correct_needed=ceil(criteria["recognition_share"]*n),
                           Q1_no_false_extraction=q1, Q2_no_misattribution=q2, Q3_position=q3,
                           Q4_recognition=q4, qualifies=q1 and q2 and q3, table=table)
    selected = ("timing" if out["timing"]["qualifies"] else
                "keyword" if out["keyword"]["qualifies"] else None)
    return dict(methods=out, selected=selected,
                ready_for_freeze=selected is not None and out[selected]["Q4_recognition"])
