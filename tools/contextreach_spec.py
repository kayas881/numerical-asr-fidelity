"""Write configs/contextreach-03d.json (Phase 03D prospective specification).

  python -B tools/contextreach_spec.py

Run once, before any Phase 03D synthesis or decoding. The stage refuses a
specification whose hash differs from its recorded receipt.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from numerical_asr_fidelity import contextreach as c  # noqa: E402

SPEC = {
 "phase": "03D",
 "purpose": "Context-reach qualification: does a lexical cue change which homophone spelling the pinned Zipformer writes for byte-identical target audio, at 1.36 s and at 3.8 s?",
 "recorded_before": "any Phase 03D synthesis and any Phase 03D decoding",
 "recognizer": "unchanged: sherpa-onnx 1.13.3 Zipformer2 INT8, greedy search, chunk 320 ms; endpoint detection not used",
 "endpoint": {
  "definition": "Finalized transcription. After the guarded target end the stream receives exactly 1,280 ms of digital silence (20,480 samples) in 20 ms packets. Then OnlineStream.input_finished() is called once and the decoder is stepped while is_ready (at most 64 steps). The text after the last step is the finalized transcript. No is_endpoint or reset.",
  "rationale": [
   "The question is which spelling the recognizer writes for fixed target audio, not when; the finalized output after declared end of input is the recognizer's own completed transcription.",
   "Trailing digital silence carries no acoustic information, and greedy transducer output is append-only, so a later state is still a causal output of the same audio.",
   "The 1,280 ms tail predates all data: it is the fixed tail of every stream since protocol v1 and the analysis plan's longest diagnostic horizon. It spans four decoder updates, against a 320 ms chunk with about 130 ms emission lag.",
   "The explicit flush removes dependence on where the target end falls relative to the 320 ms update grid."
  ],
  "disclosure": "Phase 03C exposed the analyst to numeric outcomes (all Kokoro commitments <= 820 ms after the answer end). This endpoint was not chosen from homophone outcomes; no homophone stimulus has been decoded with Kokoro.",
  "scoring": "Final word of the finalized transcript, casefolded, trailing punctuation stripped. Informative only if it is one of the pair's two spellings AND it was appended after the target-onset snapshot (the displayed text at the packet whose cutoff equals the target onset is a prefix of the final text and the final text has more words). Otherwise uninformative. The cue is never read by the scorer; it is used afterwards only to classify each pair."
 },
 "speech_source": {
  "model": "Kokoro-82M v1.0, as pinned in configs/speechsource-03c.json (same file hashes), speaker id 3 (af_heart), speed 1.2 (the Phase 03C configuration), cpu, 1 thread",
  "texts": "lowercase, every word in lexicon-us-en.txt. Each target is synthesized once from the first spelling; both spellings have identical entries in lexicon-us-en.txt (flour/flower f l ˈ W ə ɹ; sail/sale s ˈ A l; knight/night n ˈ I t; hare/hair h ˈ ɛ ɹ; piece/peace p ˈ i s; tail/tale t ˈ A l), so the model input is identical whichever spelling is used",
  "rendering": "every text rendered twice; determinism reported; the first render is canonical and its 16 kHz PCM is stored with its hash; Kokoro-specific validation (audio.kokoro_pcm) as in Phase 03C",
  "reuse": "one cached waveform per text; the same target bytes appear in all four clips of a pair (two cues x two distances)"
 },
 "panel": {
  "pairs": [dict(spellings=list(p), cues=list(q)) for p, q in c.PAIRS],
  "cue_mapping": "side 0 cue favours the first spelling, side 1 cue the second",
  "layout": "160 ms + phase silence; cue right-aligned in a 900 ms slot; silence; filler padded to 20 ms; 100 ms silence; target padded to 20 ms; 1,280 ms silence. Silence after the cue fixes the cue-slot-end-to-target-onset distance at exactly 1,360 ms (near) or 3,800 ms (distant), the v-to-answer and x-to-answer distances of the arithmetic layout, and keeps 'the' + target contiguous.",
  "fillers": {"near": c.NEAR_V2, "distant_candidates": list(c.DISTANT_V2),
              "distant_rule": "longest candidate whose 20 ms slot fits 3,800 - 80 - 100 = 3,620 ms; ties to the earlier candidate; durations only"},
  "phase": "80 x (pair index mod 4), shared by both sides and both distances",
  "technical_failures": "any text missing from the lexicon, a cue longer than 900 ms, the near filler longer than 1,180 ms, no fitting distant filler, a target longer than 1,400 ms, a failed representability/distinctness check, or a failed reconstruction stops the stage before decoding",
  "word_checks": "both spellings representable with the recognizer's 500 SentencePiece pieces (control.representable), casefold-distinct, and absent from every cue and filler"
 },
 "records": "for every stream: each genuine decoder update (cutoff, text, sherpa JSON result with tokens and timestamps), the steps drained after input_finished, first emission after onset, first emission of either spelling, revisions, causal last word at T+320/T+640/T+1280, retrospective stable-from time of the final word, finalized transcript. Causal and retrospective fields are stored separately.",
 "acceptance": {
  "per_distance": "pass if >= 10/12 decodes informative, >= 4/6 pairs with both sides correct and 0 reversed pairs; uninformative if < 10/12 informative; otherwise fail",
  "chance": "if each informative side independently picks the cue-congruent spelling with probability q, a pair is correct with q^2 and reversed with (1-q)^2",
  "operating_characteristics_all_informative": {"q=0.50": 0.018, "q=0.60": 0.078, "q=0.75": 0.370, "q=0.90": 0.868, "q=0.95": 0.971},
  "note": "Low sensitivity to moderate context use: a fail is weak evidence of absence. Positive dependence between sides (identical target audio) lowers the chance pass rate."
 },
 "interpretation": {"near|distant": {f"{a}|{b}": t for (a, b), t in c.INTERPRETATION.items()},
                    "uninformative": "a distance with < 10/12 informative decodes supports no claim; recognition of the target words, not context use, is then limiting",
                    "general": "A failed control is evidence of limited demonstrated context sensitivity, not that arithmetic context effects are impossible."},
 "budget": {"decodes": 24, "ledger_kind": "control (ceiling 24 streams, 8 s each, 192 s cumulative; set in Phase 03B for these controls)",
            "engineering": "unchanged at 244/244", "stage_wall_cap_s": 600, "stage_space_bytes": 30000000},
 "not_done": "no 63-number qualification, no research families, no Design E freeze, no research streams, no stimulus tuning or replacement after results",
 "streams": c.streams()
}

if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1]/"configs"/"contextreach-03d.json"
    out.write_bytes((json.dumps(SPEC, indent=1, ensure_ascii=False)+"\n").encode())
    print(out)
