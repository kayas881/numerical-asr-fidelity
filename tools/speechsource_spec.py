"""Write configs/speechsource-03c.json (Phase 03C prospective engineering protocol).

  python -B tools/speechsource_spec.py

Run once, before any synthesis with the selected source and before any decoding.
The stage refuses a specification whose hash differs from its recorded receipt.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from numerical_asr_fidelity import speechsource as s  # noqa: E402

SPEC = {
 "phase": "03C",
 "purpose": "Matched comparison of the pinned eSpeak source with Kokoro-82M v1.0 under the unchanged pinned Zipformer recognizer. Engineering observations only.",
 "recorded_before": "any Kokoro synthesis and any Phase 03C decoding",
 "recognizer": "unchanged: sherpa-onnx 1.13.3 Zipformer2 INT8, greedy search, chunk 320 ms, as receipted in Phase 02.5",
 "sources": {
  "espeak": "pinned stock eSpeak NG as in Phase 03B (render twice, library PCM identity, v2 edge rule, guard, 22,050 to 16,000 Hz resample)",
  "kokoro": {
   "package": "kokoro-multi-lang-v1_0 (sherpa-onnx), archive sha256 60703707bc05ccd48d60e1eb723f38b07d6e474795a0b6a588d7220400e0f7a4",
   "files_sha256": {
    "model.onnx": "b40f62b166ac8164b0627ef48a0b358eda0985e272fb03ef5252e7206305da11",
    "voices.bin": "1c5a5b983d3d50d8586d437a51f3faa2da7919ce76a013c081e65671a3447c29",
    "tokens.txt": "6ebb6bb288f20f3ae8d004d3c2ca27697da27c037d75e81a60e2a6a663f95425",
    "lexicon-us-en.txt": "7daaab53a181be9885b853a8582bf1838186317e5dadacbcef9c426d6fa0da14"
   },
   "runtime": "pinned sherpa-onnx 1.13.3 OfflineTts, provider cpu, num_threads 1, lexicon lexicon-us-en.txt, lang en-us, max_num_sentences 1",
   "voice": "speaker id 3 (af_heart, verified in model metadata)",
   "speeds": list(s.SPEEDS),
   "speed_rule": "render every text at each speed in order; use the slowest speed at which every guarded segment fits its slot (x 1000, then 480, u 800, v 800, answer 1400 ms). No fitting speed: technical failure, stop before decoding.",
   "text": "lowercase words exactly as listed; every word must be in lexicon-us-en.txt (no espeak-ng fallback); the lexicon entry of every word is recorded",
   "validation": "Kokoro-specific, not the eSpeak rules: 24,000 Hz float output, finite, peak < 1; first and last 5 ms (120 samples) of the raw output below -30 dBFS (no truncated speech); resample 24,000 to 16,000 Hz (resample_poly 2/3, Kaiser 5); the same guard as eSpeak (-60 dBFS edges, 20 ms margins, >= 60 ms, >= -45 dBFS RMS).",
   "determinism": "every text rendered twice in the same process; byte identity and maximum absolute difference are reported, not gated; the first render is canonical and its 16 kHz PCM is stored with its hash"
  }
 },
 "layout": "protocol v2 timing layout (audio.compose_v2, method timing): context slots x/then/u/then/v from 160 ms + phase, 1,240 ms silence, answer onset 4,960 ms + phase, answer padded to 20 ms, 1,280 ms tail. No-context streams have 3,560 ms of silence in place of the context. Within each source one cached segment per text, so answer PCM is byte-identical across conditions.",
 "materials": {
  "answers": "20 compound values in the research answer domain (21-89, not multiples of ten), repdigits 33..88 and 22 excluded (unit equals the decade's prefix-neighbour operand); round-robin over decades by sha256 rank of 'naf03c|answer|n'",
  "conditions": {"S": "no context (silence)", "L": "non-numeric list 'tree then tree then tree'",
                 "P": "numeric 'first then u then v' with v the prefix-neighbour of the answer's tens word (two/twenty...)",
                 "F": "the same first and u, v a numeral unrelated to the answer"},
  "first_items": list(s.FIRST),
  "context_rules": "first item: first of the rotation not related to the answer; u, f: sha256-ranked operands 1-17 not related to the answer (prefix relation or shared first four letters), u != prefix neighbour",
  "phase": "80 x (answer index mod 4); shared by all conditions and both sources",
  "negatives": "silent-answer streams matched (same prefix PCM, onset and slot length of the matched answer) for answers 0, 5, 10 and 15 in all four conditions, per source",
  "disjointness": "no arithmetic families, no plus/minus, no research seed; first items are excluded anchors or tens; tree words are not in the homophone panel"
 },
 "blocks": {
  "1": "condition S and its negatives, both sources (48 streams)",
  "2": "conditions L, P, F and their negatives, both sources (144 streams)",
  "early_stop": "after block 1: if Kokoro has a false numeric extraction in an S negative at T+640 or T+1280, or Kokoro no-context faithful at T+1280 <= 16/20, block 2 is not decoded and the recommendation is B"
 },
 "budget": {"decoder_runs": 192, "audio_seconds_max": 1536,
            "engineering_ceiling": "52 + 192 streams; cumulative engineering samples 5,881,280 used + 24,576,000"},
 "measures": "at T+320, T+640, T+1280 from answer end, per source and condition: attributable slot, complete resolution, faithful, incorrect attributable, missing or ambiguous, delayed preceding operand (context numeral in slot), inserted number words not in the answer (e.g. hundred), negatives' false extraction, revisions after onset, commitment time of the final value. Raw packet logs are kept for every stream. No numerical repair.",
 "analysis": "paired faithful-at-T+1280 comparison on identical intended items (exact McNemar); per answer, context-only versus no-context-only failures (exact sign test); descriptive tables for both sources",
 "criteria": {
  "basis": "tools/design_power_v3.py prospective grid (receipt design-power-03c-prospective.json): Design E reaches a valid correct decision with probability >= 0.8 under both D = 0 and mu = 0.20 only for independent context-slot loss r <= 0.02 with no correlated answer loss, or r <= 0.005 with correlated loss h <= 0.005; no-context fidelity f between 0.90 and 0.98 changes little once the 80% validity floor is met.",
  "proceed_context_unresolved_max": 2,
  "gross_context_unresolved_min": 5,
  "proceed_no_context_min": 19,
  "gross_no_context_max": 16,
  "gross_hard_answers_min": 2,
  "proceed": "Kokoro: 0 false numeric negatives (T+640, T+1280); 0 misattributed present streams (T+640, T+1280); attributable at T+640 in >= ceil(0.9 n); context unresolved at T+640 <= 2/60; no hard answer (all four conditions non-faithful at T+1280); no-context faithful at T+1280 >= 19/20",
  "operating_characteristics": {
   "P(context unresolved <= 2/60)": {"r=0.01": 0.978, "r=0.02": 0.881, "r=0.05": 0.417, "r=0.10": 0.053},
   "P(context unresolved >= 5/60)": {"r=0.02": 0.007, "r=0.05": 0.180, "r=0.10": 0.729},
   "P(no-context >= 19/20)": {"f=0.90": 0.392, "f=0.95": 0.736, "f=0.98": 0.940},
   "P(no-context <= 16/20)": {"f=0.90": 0.133, "f=0.95": 0.016},
   "P(0 hard answers of 20)": {"h=0.005": 0.905, "h=0.05": 0.358, "h=0.10": 0.122}
  },
  "interpretation": "Passing is a screen that justifies a larger final qualification, not evidence of 98% resolution: 0/60 unresolved still allows r up to 5.96% (one-sided 97.5%). The finite research answer set (63 values, fixed cached audio) must then be tested exhaustively for hard answers; context loss needs >= 369 slots with zero losses to bound r below 1%."
 },
 "decision": {
  "A": "Kokoro meets every proceed criterion",
  "C": "not A; Kokoro no-context faithful >= 19/20; Kokoro context unresolved >= 5/60; Kokoro context-only failures exceed no-context-only failures (exact one-sided sign test p < 0.05); eSpeak shows the same direction",
  "B": "otherwise (including the early stop)",
  "note": "computed by speechsource.decide; reported as is"
 },
 "streams": s.streams()
}

if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1]/"configs"/"speechsource-03c.json"
    out.write_bytes((json.dumps(SPEC, indent=1, ensure_ascii=False)+"\n").encode())
    print(out)
