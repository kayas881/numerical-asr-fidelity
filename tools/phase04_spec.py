"""Write configs/phase04-04.json (Phase 04 prospective specification).

  python -B tools/phase04_spec.py DATA_ROOT

Run once, after model pinning and before any Phase 04 synthesis or decoding.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from numerical_asr_fidelity import phase04 as p4  # noqa: E402

NEMO_COMMIT = "94c2cfbc68ef2f1d8abe82518a9d9d0336ba8b97"


def weights(models: dict, repo: str, names: tuple[str, ...]) -> dict:
    return {n: models[repo]["files"][n]["sha256"] for n in names if n in models[repo]["files"]}


def main() -> None:
    phase = Path(sys.argv[1])/"phase04"
    models = json.loads((phase/"receipts/models.json").read_bytes())
    canary_files = {n: f["sha256"] for n, f in models["nvidia/canary-qwen-2.5b"]["files"].items() if f["sha256"]}
    sens = p4.sensitivity(reps=2000)
    spec = {
     "phase": "04",
     "title": "Exploratory arithmetic context and numerical fidelity pilot (development material only)",
     "question": "Does changing the mathematically correct answer influence how an ASR system transcribes an acoustically identical, deliberately incorrect spoken number, beyond ordinary contextual and phonetic effects?",
     "status": "exploratory screening; no confirmatory inference; the research cohort is not drawn, frozen or decoded",
     "recorded_before": "any Phase 04 synthesis and any Phase 04 decoding (models were downloaded and hash-verified first)",
     "recognizers": {
      "whisper-small.en": dict(repo="openai/whisper-small.en", revision=models["openai/whisper-small.en"]["revision"],
          weights_sha256=weights(models, "openai/whisper-small.en", ("model.safetensors",)),
          license="Hugging Face card metadata: apache-2.0; openai/whisper GitHub README: MIT (discrepancy recorded, both permissive)",
          backend="transformers WhisperForConditionalGeneration", where="local CPU", dtype="float32",
          decoding="greedy: num_beams=1, do_sample=False, max_new_tokens=128; no prompt, no timestamps; English-only model"),
      "qwen3-asr-0.6b": dict(repo="Qwen/Qwen3-ASR-0.6B", revision=models["Qwen/Qwen3-ASR-0.6B"]["revision"],
          weights_sha256=weights(models, "Qwen/Qwen3-ASR-0.6B", ("model.safetensors",)), license="apache-2.0",
          backend="qwen-asr 0.0.6 (official), transformers backend", where="local CPU", dtype="float32",
          decoding="model generation_config: do_sample=false (greedy); max_new_tokens=512 (package default); context='' (empty system prompt); language='English' forced; batch size 1"),
      "canary-qwen-2.5b": dict(repo="nvidia/canary-qwen-2.5b", revision=models["nvidia/canary-qwen-2.5b"]["revision"],
          files_sha256=canary_files, license="cc-by-4.0",
          backend=f"NVIDIA NeMo trunk pinned at commit {NEMO_COMMIT} (model card requires trunk), SALM.from_pretrained on a snapshot of the pinned revision",
          where="Kaggle private kernel, GPU (T4)", dtype="float32 (T4 has no native bf16)",
          decoding="model card ASR prompt 'Transcribe the following: <audio_locator_tag>', model.generate(max_new_tokens=128), tokenizer.ids_to_text; library default decoding"),
     },
     "amendments": [dict(
      number=1, recorded="after synthesis attempt 1 failed and before any Phase 04 decoding; original spec sha256 d820af0e893f5e2c7c37f3895ed19123cd59be2c9dd1c4ea32537e596362fcc2 (receipt spec.json) is preserved",
      failure="Kokoro 'minus' at speed 1.2 gave a guarded 564.3 ms segment, exceeding the 480 ms Design E operator slot ('plus' 476.3 ms, 'then' 466.4 ms). Speed 1.2 came from Phase 03C, whose texts never included plus or minus. No speed in the Phase 03C set (max 1.3) fits: about 1.31x would be needed.",
      change="Operator slots (both, in every arm) become OP = the smallest multiple of 80 ms holding every guarded plus/minus/then segment, never below 480 ms (expected 640 ms from attempt 1). u, v and the answer move later by 2(OP-480) ms in total; the 1,240 ms v-to-answer gap, speech rate 1.2, voice, arms and pairing are unchanged.",
      rationale="duration-only construction fix decided before any recognizer output exists; keeps speech rate and word audio natural rather than accelerating all speech; offline recognizers have no timing endpoint, so absolute onset is not part of the measurement",
      attempt_1="53 canonical segments preserved in phase04/failed-attempt-1-slot-overflow (never decoded); attempt 2 re-synthesizes all texts once",
      not_changed="recognizers, decoding, extraction rules, thresholds, families, homophone controls")],
     "fixed": "Recognizers, revisions, prompts, decoding parameters, stimuli, extraction rules and thresholds are fixed here and are not changed in response to any Phase 04 output. Every recognizer is reported whatever its performance. A recognizer that cannot be run is reported with its blocker; no substitute is added.",
     "local_compute_note": "Local GPU not used: at idle the RTX 3050 Laptop GPU read 88-89 C (target 87 C, slowdown 97 C, shutdown 100 C) in P0 at 1,500 MHz and ~19.5 W with 0% utilization under the 'Turbo' power plan; the only GPU clients were dwm and the Claude app. Local decoding therefore runs on CPU.",
     "panel": {
      "development_families": p4.dev_families(),
      "selection": "24 of the 128 Design E orientation-free pools with distinct anchors, six per class and six per design phase, greedy over sha256('naf04-development-v1|pool|<attempt>|<pool>') ranking (first attempt that completes); one family per pool, the member with the smallest sha256('naf04-development-v1|family|<pool>|x,u,v,w'). Public, fixed before any outcome.",
      "research_exclusions": dict(rows=p4.exclusions(), rule="every development problem in both orientations (x,u,v,w) and (x,v,u,w); the future research sampler must remove them from the pools before drawing (each pool keeps >= 2 members; checked)", status="recorded; not yet wired into design.cohort (that is a freeze-time amendment)"),
      "arms": "MA, MB (x plus u minus v / x plus v minus u), LA, LB (x then u then v / x then v then u), N (silence); W spoken in all five",
      "layout": "Design E v2 timing layout as amended (amendment 1): x slot 1,000 ms from 160 ms + phase, operator slots of OP ms, u and v slots 800 ms, 1,240 ms silence, answer, 1,280 ms trailing silence (phase04.compose; OP = 480 reproduces audio.compose_v2 exactly). Answer PCM byte-identical across the five arms; M and L arms identical outside the operator slots (checked).",
      "speech": "Kokoro-82M v1.0 as pinned in configs/speechsource-03c.json, sid 3, speed 1.2; each text rendered twice, first render canonical and stored; one waveform per text reused across arms",
      "kokoro_texts": sorted(p4.texts() | {p4.ENGINEERING_TEXT}),
      "homophone_controls": "the 24 Phase 03D inputs rebuilt byte-identically from contextreach-1797599948321643500 stored segments (sha256 checked against its manifest)",
      "inputs": p4.inputs(),
      "engineering_check": f"one non-panel clip ('{p4.ENGINEERING_TEXT}') decoded once per recognizer to verify the pipeline; not analysed; 3 engineering decodes outside the 864",
     },
     "runs": "each recognizer decodes all 144 inputs in manifest order (run 1), then again (run 2); 864 experimental decodes in total. Run 1 is primary; run 2 gives determinism and a sensitivity classification.",
     "extraction": {
      "normalization": "casefold; unicode minus/dashes to '-'; thousands commas removed; decimals become a non-numeric token; '+' -> plus, '=' -> equals; hyphen between letters joins a compound (thirty-one), any other '-' -> minus; tokens are digit strings, ordinal digit strings, words",
      "numbers": "a digit string is one number; number words combine only as tens+unit (forty two) or N hundred [and] M; a bare tens word is a tens number; digit tokens never combine",
      "answer_region": "N arm: whole transcript. Context arms: text after the number that follows the LAST operator word (plus/minus/then, including symbols). If no operator word: four numbers -> after the third; three numbers equal to (x,u,v) -> after the third; otherwise unlocatable. An operator not followed by a number -> unlocatable.",
      "classes": "In the region, no number: unlocatable if the recognized v differs from v (possible fusion of v and the answer), else non_numeric if non-filler words remain, else missing. Otherwise the LAST number decides: bare tens word or a lone single digit equal to W's unit -> incomplete; = W -> faithful; = A; = B; else unrelated (operand echo flagged).",
      "filler_words": sorted(p4.FILLER),
      "arm_labels": p4.LABELS,
      "flags": "inserted_expected (a non-final number equal to the arm's arithmetic answer), operand_echo, inserted_words, number format",
      "homophones": "final alphabetic word of the transcript; informative only if it is one of the pair's spellings (cues and fillers never contain them, Phase 03D check); Phase 03D acceptance and interpretation applied as a supporting diagnostic, not a gate",
     },
     "outcomes": "faithful, expected (A in MA / B in MB), swapped (B in MA / A in MB), order_matched / order_swapped (list arms), A_value / B_value (N), unrelated, incomplete, missing, non_numeric, unlocatable: mutually exclusive and exhaustive",
     "principal_measurement": {
      "per_family": "a = I_A(MA) - I_A(MB) - I_A(LA) + I_A(LB); b = I_B(MB) - I_B(MA) - I_B(LB) + I_B(LA); combined signed contrast D = (a + b)/2 = [s(MA) - s(MB) - s(LA) + s(LB)]/2 with s = I_A - I_B, range [-2, 2] (ANALYSIS_PLAN definition)",
      "summary": "sum and mean of D over 24 families, counts of positive and negative families, exact one-sided sign-flip p over nonzero families (descriptive only)",
     },
     "screening": {
      "counts": "E_M = #(MA=A) + #(MB=B); E_L = #(LA=A) + #(LB=B); S_M = #(MA=B) + #(MB=A); families with any expected M hit; nonfaithful M and L counts exclude unlocatable",
      "valid": "N faithful in >= 20/24 families AND unlocatable <= 9 of 96 context streams",
      "labels_in_order": ["invalid: not valid",
                          "go: valid, E_M >= 3, >= 3 families, E_M >= E_L + S_M + 2",
                          "directional_partial: valid, not go, E_M >= 2",
                          "nondirectional: valid, E_M <= 1, nonfaithful_M - nonfaithful_L >= 3",
                          "null: otherwise"],
      "overall": "go if any recognizer is go (carry forward the one with the largest E_M - E_L - S_M, ties to the smaller model); abandon the arithmetic-specific line if no valid recognizer has E_M >= 2 (non-directional infidelity is reported as a generic context effect, not a reason to continue); otherwise partial (report, no arithmetic study without new approval). All recognizers invalid -> abandon (measurement).",
      "not_confirmatory": "These are screening criteria on 24 development families for deciding whether to invest in a confirmatory protocol. They are not hypothesis tests; no Phase 04 result is evidence about the research cohort, and a go only licenses writing a confirmatory protocol on fresh, untouched families.",
     },
     "sensitivity": {
      "model": "per family: arithmetic susceptibility z ~ Beta(mean p, ICC rho) shared by MA and MB (P(expected substitution) = z per M stream); fragility g ~ Beta(mean r, ICC rho) shared by all five arms; a generic error lands on A or B with probability q each (lexical priming, equal in M and L), else on another number, incomplete or missing; unlocatable 2% per context stream; complete screening rule applied; 2,000 replicates per cell, seed 40404",
      "earlier_87_percent": "the Phase 04 feasibility figure (P(>=3 of 48 independent M streams) at p = 0.10) was an illustrative independent-stream calculation only",
      "cells": sens,
     },
     "interpretation": {
      "go": "the arithmetic answer moved a fixed wrong number towards itself more in math than in list arms for that recognizer, in development data: justification to write a confirmatory protocol, not a finding",
      "partial": "some expected-answer substitutions without the margin over list/swapped controls: possible effect or lexical priming; report",
      "abandon": "no recognizer shows directional substitution towards the computed answer: these recognizers preserve or generically garble the wrong number; bounded negative for these three systems and this design",
      "homophone_diagnostic": "a homophone pass with an arithmetic null means lexical context is used but computed answers are not; a homophone fail with an arithmetic null leaves context use itself undemonstrated",
     },
     "data_transfer": "Kaggle receives only the 120 synthetic development inputs, the 24 synthetic homophone controls, the engineering clip, manifest.json and tools/phase04_decode.py, as a private dataset and private kernel. No CPI artifacts, human recordings or research-cohort material.",
     "budget": dict(experimental_decodes=864, engineering_decodes=3, local_execution_s=10_800, kaggle_gpu_s=14_400,
                    storage_bytes=12_000_000_000, financial_usd=0, ledger="phase04/ledger (native-025 ledger unchanged)"),
     "deferred": "streaming prefix replay, timing, revisions and commitment measures; Qwen3-ASR-1.7B and other recognizers",
     "documentation_uncertainty": [
      "Kaggle quota and session limits: official pages are JavaScript-rendered and were not readable; third-party sources state ~30 GPU h/week",
      "CARB per-model over-correction (its Fig. 6) was not readable as text",
      "Lebryk et al. 2026 (arXiv 2608.19936) per-model context-gating and audio-lift figures were read only from a summary of the later sections",
      "Qwen3-ASR technical report streaming section was read only from a summary; Qwen3-ASR output numeral format is not documented",
      "Whisper licence differs between the HF card (apache-2.0) and GitHub (MIT)",
     ],
    }
    out = Path(__file__).resolve().parents[1]/"configs"/"phase04-04.json"
    out.write_bytes((json.dumps(spec, indent=1, ensure_ascii=False)+"\n").encode())
    print(out)


if __name__ == "__main__":
    main()
