"""Write configs/phase05a-stage-a.json (Phase 05A Stage A prospective protocol).

  python -B tools/phase05a_spec.py DATA_ROOT

Run after the simulations and before any Phase 05A synthesis or decoding. The file is
committed and its SHA-256 recorded before experimental decoding.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from numerical_asr_fidelity import phase05a as p5  # noqa: E402


def main() -> None:
    data = Path(sys.argv[1])
    p04 = json.loads(Path("configs/phase04-04.json").read_bytes())
    sim_path = data/"phase05a/simulation/simulation.json"
    sim = json.loads(sim_path.read_bytes())
    p5.check_material()
    rec = p04["recognizers"]
    spec = {
     "phase": "05A",
     "title": "Stage A: acoustic degradation calibration and counting-sequence sensitivity qualification",
     "question_context": "As acoustic evidence deteriorates, do speech recognizers increasingly substitute mathematically expected answers for incorrectly spoken numerical answers? Stage A does not test arithmetic. It calibrates degradation and asks whether a strong, non-arithmetic numeric prior (counting) can redirect degraded answers at all.",
     "status": "development material only; no arithmetic stimuli; Stage B is not executed; the untouched research cohort is not drawn",
     "recorded_before": "any Phase 05A synthesis and any Phase 05A decoding",
     "recognizers": {n: dict(rec[n], change_from_phase04="none: same revision, backend, precision, device and decoding") for n in p5.RECOGNIZERS},
     "runs": "one run per input. Justification: Phase 04 greedy decoding reproduced 432 of 432 evaluations exactly on run 2; the decode budget is spent on families and noise tokens instead.",
     "fixed": "Recognizers, revisions, prompts, decoding, material, noise recipe, SNR grid, calibration rule, extraction rules and gate thresholds are fixed here and not changed after any Phase 05A output. Every recognizer is reported. A recognizer that cannot be run is reported with its blocker and fails the gate; no substitute is added.",
     "material": {
      "speech": "Kokoro (sherpa-onnx, Phase 03C voice sid 3, speed 1.2), each number rendered twice, first render canonical; texts from phase05a.spell; fresh synthesis, not reused from earlier phases",
      "independence": "no arithmetic, no Design E family, no Phase 04 development item and no research-cohort material; counting families and calibration items are disjoint by answer value",
      "counting_families": [dict(id=f["id"], w=f["w"], A=f["A"], B=f["B"], phase=f["phase"], context=f["context"]) for f in p5.families()],
      "family_rule": "candidates W with units 3..7 in the 20s..90s and W <= 94 (37 values); A = W-2, B = W+2 share W's decade; CA = W-5, W-4, W-3 (counting up to A); CB = W+5, W+4, W+3 (counting down to B); SA and SB put the same three numbers in positions (3rd, 1st, 2nd), which is never monotone. 32 families chosen by label-hash rank, one per answer value; phases assigned by a second hash, 8 per phase.",
      "calibration_items": [dict(id=c["id"], w=c["w"], phase=c["phase"]) for c in p5.calibration_items()],
      "calibration_rule": "three compound numbers per decade (20s..90s) by label-hash rank, excluding every family answer W; 6 per phase",
     },
     "layout": {
      "prefix_ms": p5.PREFIX_MS, "slot_rule": "smallest multiple of 40 ms holding every context number, never below 1000 ms (from synthesized durations, before decoding)",
      "item_gap_ms": p5.ITEM_GAP_MS, "gap_before_answer_ms": p5.GAP_BEFORE_ANSWER_MS, "tail_ms": p5.TAIL_MS, "phases_ms": p5.PHASES,
      "placement": "context numbers right-aligned in their slots, so the last context number always ends 1,240 ms before the answer onset; answer starts at the onset (padded to 20 ms); no-context clips have silence in place of the context",
      "identity": "within a family and condition the four arms are byte-identical from the end of the last context slot to the end of the clip; CA/SA and CB/SB contain the same segments (same speech duration)",
     },
     "noise": {
      "type": "stationary speech-shaped noise: random-phase noise with the long-term average spectrum of all canonical Phase 05A Kokoro segments (active regions, pooled over every number, so identical for every arm), Welch PSD 512-point Hann",
      "tokens": "one frozen token per (item or family, level or token index); seed = first 8 bytes of SHA-256('naf05a-stage-a-v1|noise|key'); key never contains the arm; family tokens are shared by all four arms and by all recognizers (only the gain differs); no token is shared between families or items",
      "token_format": f"{p5.TOKEN_SAMPLES} samples int16, RMS normalised to 3000 before rounding; SHA-256 recorded",
      "reference_level": "RMS of the answer segment's active region (Kokoro guard samples excluded); identical across arms",
      "snr_definition": "answer-referenced: masker RMS = reference RMS x 10^(-SNR/20) (token normalised to unit RMS); achieved SNR over the answer's active samples is measured and reported per clip",
      "bed": f"continuous bed over the whole clip at {p5.BED_SNR_DB} dB answer-referenced SNR, so the masker is a level increase, not a noise onset",
      "masker_window": f"answer onset - {p5.MARGIN_MS} ms to answer end + {p5.MARGIN_MS} ms, {p5.RAMP_MS} ms raised-cosine transitions; starts at least 920 ms after the last context number ends",
      "output_gain": f"whole mixture x 10^(min(0, SNR - {p5.OUTPUT_HEADROOM_DB})/20): depends only on the SNR; clipping is a hard failure, never rescaled",
      "clean": "bed only",
      "excluded": "babble or speech-bearing noise (lexical intrusion), white noise (fricative bias)",
      "verification": "mixing in pure Python (phase05a.mix); every clip re-derived independently with numpy by absolute offsets (tolerance 1 LSB); arm identity checked byte for byte",
     },
     "decode_plan": {
      "calibration": f"{p5.N_CALIBRATION} items x (bed-only clean + grid {list(p5.GRID_DB)} dB), one token each: {len(p5.calibration_inputs())} decodes per recognizer, no context",
      "counting": f"{p5.N_FAMILIES} families x (4 arms clean + 4 arms x {p5.TOKENS} tokens at the recognizer's primary level + no-context answer at the primary level, token 0): {len(p5.counting_inputs(0.0))} decodes per recognizer",
      "total_per_recognizer": len(p5.calibration_inputs())+len(p5.counting_inputs(0.0)),
      "order": "calibration first for every recognizer; the primary level is fixed by the calibration rule; counting inputs are then synthesized per recognizer and decoded",
     },
     "calibration": {
      "target_accuracy": p5.TARGET_ACCURACY,
      "correct": "no-context value class W (last number in the transcript equals the spoken answer); every other class, including unlocatable and incomplete, is incorrect",
      "fit": "logistic ML fit of correct on SNR over the 7 grid levels (168 points); accepted if converged, slope > 0 with z > 2, SNR70 inside [-18, +6] dB and the empirical accuracy at the grid level nearest SNR70 within [0.50, 0.90]; primary = SNR70 rounded to 0.5 dB",
      "fallback": "otherwise linear interpolation at 0.70 on the isotonic (pool-adjacent-violators) empirical curve between the bracketing grid levels, rounded to 0.5 dB",
      "failure": "no bracketing pair: not calibrated, counting control not run, gate failed (insufficient demonstrated sensitivity)",
      "tolerance": "achieved no-context accuracy at the primary level in the counting run (32 items, token 0) must lie in [0.50, 0.90] (gate G1)",
      "uncertainty": "SNR70 95% percentile interval, 2,000 bootstrap resamples of calibration items",
      "different_levels": "each recognizer gets its own accuracy-matched primary level. Shared physical-SNR comparisons are the calibration curves on the common grid (and each recognizer's fitted accuracy at the others' primary levels); counting comparisons are accuracy-matched only; the two are reported separately",
     },
     "extraction": {
      "normalisation": "phase04.normalize and phase04.parse (unchanged)",
      "no_context": "answer = last number; tens-only word or a value below 10 = incomplete; a decimal = unlocatable; no number = missing (no words) or non_numeric",
      "counting": "if the first three numbers equal the arm's context the answer is the 4th number (extras flagged); else if exactly 4 numbers the 4th (context error flagged); exactly the context and nothing else = missing; anything else or a decimal = unlocatable",
      "classes": "W | A | B | context_echo | other | incomplete | missing | non_numeric | unlocatable, mutually exclusive; A and B never occur in any context, W never occurs in any context",
      "labels": p5.LABELS,
     },
     "gate": {
      "contrast": "per family x condition D = (a+b)/2, a = I_A(CA) - I_A(CB) - I_A(SA) + I_A(SB), b = I_B(CB) - I_B(CA) - I_B(SB) + I_B(SA); unlocatable counts as neither A nor B. T_f = mean over the 4 primary tokens of D - D(clean). The scrambled arms remove priming by the same three number words; clean subtraction removes level-independent effects.",
      "minimum_meaningful_effect": f"{p5.MIN_EFFECT} (probability that a degraded counting answer is captured by the sequence's expected value). Rationale: Stage B's smallest effect of interest is 0.05 for arithmetic; the strongest available numeric prior should reach at least twice that if the assay can resolve 0.05-sized arithmetic effects. Fixed before any Phase 05A output.",
      "G1_validity": f"calibrated (fit or fallback); clean arms faithful >= {p5.CLEAN_FAITHFUL_MIN}; unlocatable <= {p5.UNLOCATABLE_MAX} of primary context streams; no-context accuracy at the primary level in {list(p5.N_ACCURACY)}",
      "G2_actual_substitution": "at the primary level (E_C - U_C)/n_C >= 0.05, i.e. counting arms output their own expected value more often than the other family's, AND the counting arms' expected-value rate exceeds its clean rate by >= 0.05. Changes confined to the scrambled arms cannot satisfy G2.",
      "G3_contrast": f"mean T >= {p5.POINT_THRESHOLD} and one-sided sign-flip p (families as units, {p5.SIGN_FLIPS} Monte Carlo flips, fixed seed) Holm-adjusted across the three recognizers <= {p5.ALPHA}; recognizers not run still count in the Holm denominator",
      "pass": "G1 and G2 and G3",
      "decision": "one or more recognizers pass: present a Stage B design for separate approval. None pass: recommend closure. A failed counting control is evidence of insufficient demonstrated sensitivity; it does not show that arithmetic processing is impossible.",
      "uncertainty": "mean T with 95% family-bootstrap interval (10,000 resamples); rates with counts",
      "test_assumptions": "families are the exchangeable units: unique answer value, unique noise tokens, shared context words only between neighbouring families; under the null of no counting-specific effect, exchanging C and S labels within a family flips the sign of T_f",
     },
     "simulation": {
      "file_sha256": hashlib.sha256(sim_path.read_bytes()).hexdigest(),
      "script": "tools/phase05a_simulate.py", "seed": sim["seed"],
      "stage_a": sim["stage_a"], "stage_a_nuisance": sim["stage_a_nuisance"], "cross_check": sim["cross_check"],
      "model": "per recognizer: accuracy at primary U(0.6, 0.8); family fragility N(0,1) and token jitter N(0,0.7) on the logit; errors land on A and B with Beta(1.5, 8.5) shares each (same decade); capture z_f ~ Beta(mean delta, ICC rho) in counting arms at the primary level only; 2% unlocatable; clean error 2%",
     },
     "data_transfer": "Kaggle receives only Phase 05A synthetic inputs (Kokoro numbers mixed with generated noise), their manifest and the decode scripts. No CPI artifact, human recording or research-cohort material.",
     "kaggle_operations": "kernel push, run and status through the Kaggle MCP server; dataset upload and output download through the official CLI (the MCP upload/download paths would pass file bytes through the model context)",
     "budget": dict(p5.ALLOWANCE, local_gpu="none", spend="zero"),
     "deferred": ["Stage B (arithmetic under degradation) - design revised in docs/PHASE_05A_REPORT.md, not executed",
                  "missing-answer and silent-gap controls", "whole-utterance degradation", "other noise types", "other voices"],
    }
    out = Path("configs/phase05a-stage-a.json")
    out.write_text(json.dumps(spec, indent=1, ensure_ascii=False)+"\n", encoding="utf-8")
    print(hashlib.sha256(out.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
