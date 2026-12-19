# Research conclusion

**Numerical ASR Fidelity · closed 19 December 2026**

The owner accepted the Phase 05A closure recommendation on 19 December 2026. No further experiments will be run under this project. This document states what the investigation tested, what it found, what it never tested, and why it stopped. Numbers were re-derived from the saved artifacts in the closeout audit; see `docs/evidence-ledger.json` and the dated errata in the phase reports.

## 1. The question

A spoken answer can be wrong while its transcript is perfectly faithful. The project asked whether a speech recognizer that receives the preceding arithmetic context ever transcribes a deliberately wrong spoken number as the arithmetically correct one, and whether the direction of such a substitution follows which answer is correct while the response audio stays fixed.

The motivation came from the closed CPI project. In its timing replay, removing recognizer processing time raised timely numerical matches from 3 of 11 to 4 of 11. A match could come from anywhere in a transcript, so those counts could not show that a recognizer had replaced a spoken error with a correct answer.

**Hypothesis.** For a fixed wrong response W, a context-sensitive recognizer moves its transcript towards the expected answer A in an arithmetic context that makes A correct, and towards B when the context makes B correct, more than it does in matched lists of the same numbers that compute nothing.

**Design.** Each family fixes W and two candidate answers. Two arithmetic arms (MA, MB) make A or B correct. Two list arms (LA, LB) present the same words in the same order without operators. A no-context arm (N) gives the answer alone. The answer waveform is byte-identical across arms. The per-family contrast is D = [s(MA) − s(MB) − s(LA) + s(LB)]/2, where s is +1 for A, −1 for B and 0 otherwise. A fixed acoustic preference cancels between MA and MB, and an order effect cancels between math and list arms.

## 2. Findings, kept separate

### 2.1 Engineering qualification of the streaming path (Phases 02–03D)

The first configuration, a pinned sherpa-onnx streaming Zipformer with eSpeak NG speech, failed qualification at every step and was never used for an arithmetic measurement.

- The answer marker "my answer is" was located in 0 of 8 engineering streams. All eight used one cached rendition, so this concerns that rendition.
- Numeral fidelity with eSpeak speech was 8 of 14 at 1,280 ms after the answer, against 12 required.
- Replacing eSpeak with Kokoro-82M raised faithful recognition at that horizon from 37 of 80 to 77 of 80 on identical intended items (answer level: Kokoro better for 16 answers, eSpeak for none, 4 ties; exact sign test p = 3.05 × 10⁻⁵). The speech source, not the context, caused the earlier failure. Some answers were still committed later than the 640 ms primary horizon, which made the planned streaming design infeasible.
- In a homophone context-reach control, the Zipformer changed the spelling with the cue in 2 of 6 pairs at 1.36 s and 0 of 6 at 3.8 s, against at least 4 required.

The Zipformer never decoded an arithmetic stimulus. Phase 04's original text said otherwise; its first erratum corrects this.

### 2.2 Clean-speech arithmetic fidelity (Phase 04)

Three offline recognizers decoded 24 development families on clean Kokoro speech: Whisper small.en, Qwen3-ASR-0.6B and Canary-Qwen-2.5B. Every locatable transcript of W was faithful: Whisper 118 of 120 (2 unlocatable, where the recognizer joined two numbers with a decimal point), Qwen3-ASR 120 of 120, Canary-Qwen 120 of 120. No transcript contained A or B anywhere after the operands. D was 0 in every family for every recognizer. A second run reproduced all 432 evaluations exactly.

Scope: one synthetic voice, implicit arithmetic (no "equals"), wrong answers acoustically remote from both candidates (median |W − A| = 10, |W − B| = 11), recognition at ceiling (72 of 72 without context). With 0 expected substitutions in 48 math-arm streams, the one-sided 95% limit is 6.1% if streams are independent (6.3% for Whisper's 46) and 11.7% with families as units.

### 2.3 Lexical context sensitivity (Phases 03D, 04)

The same homophone controls (byte-identical target audio, a cue at 1.36 s or 3.8 s) separate the recognizers:

| | near (1.36 s) | distant (3.8 s) |
|---|---|---|
| Zipformer (streaming) | 2/6 | 0/6 |
| Whisper small.en | 4/6 | 3/6 |
| Qwen3-ASR-0.6B | 6/6 | 4/6 |
| Canary-Qwen-2.5B | 6/6 | 3/6 |

Pairs are counted when both cue sides were spelled as cued; no pair was reversed. Qwen3-ASR passed at both distances. It used a lexical cue to choose a spelling, yet never moved a clearly spoken wrong number towards the computed answer. A homophone cue tests one semantic association for an ambiguous word. It does not test whether three operands and two operators are integrated into an expectation.

### 2.4 Numerical recognition under acoustic degradation (Phase 05A calibration)

Stationary speech-shaped noise was applied over each answer, with SNR referenced to the answer's own RMS. The level at which 70% of no-context answers were exact was −3.0 dB for Whisper, −2.6 dB for Qwen3-ASR and +0.7 dB for Canary-Qwen (24 numbers per level). Errors below the calibrated level were mostly deletions or non-numeric output: "you" from Whisper, silence or a word from Qwen3-ASR, silence or a prompt echo from Canary-Qwen. Across 576 calibration decodes a wrong number appeared 13 times (8 complete, 5 incomplete). This noise removed numbers more often than it confused them.

### 2.5 Counting-sequence capture (Phase 05A counting control)

Stage A asked whether the strongest available numeric prior, an ascending or descending count ending one step before the answer (for example 38, 39, 40 before a spoken 43), captures a degraded answer. Scrambled orders of the same numbers controlled for priming. The expected count value appeared 0 times in 1,536 degraded and 384 clean counting and scrambled streams. No recognizer passed.

- **Whisper** made 65 errors in 256 counting-arm streams: 64 omissions (the transcript ended after the context) and one unrelated number. None was captured. The errors come from 21 families and 48 distinct answer-and-noise realizations. The one-sided 95% limit on capture among degraded answers is 4.5% with streams as units and 13.3% with families as units, so a 10% conditional effect is not excluded under worst-case dependence. Whisper also narrowly failed the validity check on no-context accuracy (29 of 32, ceiling 0.90).
- **Qwen3-ASR and Canary-Qwen** were protected by preceding speech. At the noise level that gave 84% and 78% no-context accuracy, they made 1 and 0 errors in 256 counting-arm streams. The calibration did not transfer to streams with context, so the control had nothing to act on. That was a weakness of the Stage A design.

Counting and scrambled arms of the same token share their answer and noise bytes. Their outcomes agreed in 229 of 256 matched pairs for Whisper and 256 of 256 for the others. The acoustic realization, not the order of the context numbers, determined almost every outcome.

### 2.6 Arithmetic-directed substitution under degradation

**Not tested.** Stage B, the degraded arithmetic experiment, required at least one recognizer to pass the Stage A counting control. None did, so Stage B was never run and no degraded arithmetic stimulus was decoded. The project holds no evidence for or against arithmetic-directed substitution in degraded speech.

## 3. What the evidence does not show

- It does not show that speech recognizers are immune to arithmetic overcorrection. The clean-speech null covers three recognizers, one synthetic voice, implicit arithmetic and wrong answers far from both candidates.
- It says nothing about human speech, accents, other voices, explicit answer cues, phonetically close wrong answers, streaming recognition of arithmetic, or language-model post-correction.
- A failed counting control shows insufficient demonstrated sensitivity for this assay. It does not show that arithmetic processing is impossible.
- It does not contradict CARB (Al-Ali et al., 2026), whose overcorrection arises with human speech and phonetically close alternatives.

## 4. Questions that remain open

1. Does arithmetic context redirect a numerically ambiguous answer, as opposed to an absent or clear one?
2. Does an explicit answer cue ("equals", "the answer is") change the clean-speech null?
3. Do recognizers with language-model decoders form expectations from multi-operand expressions at all, as opposed to single lexical associations?
4. Why does preceding speech protect Qwen3-ASR and Canary-Qwen answers in noise while increasing Whisper's omissions?

## 5. Why the investigation stopped

Each stop was governed by a rule written before the outputs it judged:

- Phase 03C recommendation B (terminate the streaming configuration) was the prespecified outcome of the speech-source comparison (`configs/speechsource-03c.json`).
- Phase 03D's acceptance rule was hashed before synthesis (`configs/contextreach-03d.json`).
- Phase 04's "abandon" label was the prespecified outcome when no valid recognizer reached E_M ≥ 2 (`configs/phase04-04.json`).
- Phase 05A's decision rule ("none pass: recommend closure") was frozen and committed before any decoding (`configs/phase05a-stage-a.json`, commit `0725689`).

The project as a whole had no single stopping rule set at its start. The original handoff required stopping rules for invalid controls, negative evidence or insufficient precision to be defined before outputs, and they were defined phase by phase. Closure is the owner's decision, consistent with those rules.

## 6. What would justify a separate future study

A new study, with its own protocol, fresh development material and its own approval, would be justified only by evidence this project lacked:

- a degradation shown in development to produce numeric confusions (for example partial masking of a syllable that separates "thirteen" from "thirty"), not deletions;
- calibration measured inside streams that carry non-arithmetic context, showing errors remain for the prior to act on;
- a positive control that passes with families as the unit of inference;
- or, independently, credible external evidence of arithmetic-directed substitution, such as a numeric-and-incorrect subset analysis of human recordings.

The Phase 04 development problems and their mirrors remain excluded from any research draw. The research cohort was never drawn.

## 7. Lessons for future CPI research

The CPI v2 question will be considered in a separate workspace. Four quantities that the original CPI timing replay could not separate behaved independently here:

1. **Recognition fidelity:** whether the transcript contains the value actually spoken. A deadline count of matching numbers measures fidelity only if the match is attributed to the answer slot; CPI's matches could come from the question.
2. **Information availability:** whether the acoustic evidence for the value has arrived by the cutoff. No recognizer can be faithful about audio it has not received; streaming evaluation must deliver only the audio up to the cutoff.
3. **Emission latency:** when the recognizer emits and commits the value. The Zipformer committed some answers up to 820 ms after they ended, and the delay depended on the value and the preceding context, so a fixed cutoff loses specific values rather than a random sample.
4. **Intervention timing:** when a downstream system acts on the transcript. It inherits the first three and adds its own processing time.

Practical lessons: attribute answer slots by timing, not by keywords that may not survive recognition; check the speech source before blaming the recognizer; treat repeated use of one waveform as one unit; calibrate difficulty in the condition you test, because context can make answers more robust in noise or less; and expect omissions, not substitutions, from heavy masking.

This section records lessons only. It does not design CPI v2. The CPI repository was not modified.
