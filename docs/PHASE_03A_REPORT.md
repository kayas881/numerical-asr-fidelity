# Phase 03A report: protocol revision and scientific qualification

Status: for owner review. The protocol is not frozen. No seed was drawn, no research family was selected, and no development control or research stimulus was synthesized or decoded. Spend: zero. No remote and no push. Current limits (docs/NATIVE_AMENDMENT.md) stay in force until the owner approves section 9.

## 1. Headline findings

1. **The answer marker does not survive recognition.** In the prospectively hashed 8-stream engineering check, the parser located "my answer is" in **0 of 8** streams at T+640 and at T+1280 (97.5% one-sided upper bound on survival: 37%). Recognized forms included "MY", "MY ANSWER", "MAN" and "MEN MAY MEAN MAN". Under protocol v1, every W context slot would be unresolved and the study would fail its 29/32 anchor floor. **Protocol v1 is not executable as written.**
2. **Design C buys diagnostics, not primary evidence.** The primary contrast uses only W responses. C (96×5×3) has the same decision behaviour as B (96×5×1) at three times the streams. For C's budget, sampling every anchor×stratum pool once (n = 256 W families) plus A/B diagnostics on 32 families costs 1,600 streams and roughly doubles power.
3. **The current confidence bound is fragile.** The product (all-in betting) bound returns −2/+2 if a single family has all four W context slots unresolved. That blocks both a positive and an "against magnitude" verdict. A fixed-fraction betting bound (λ = 0.9) is valid under the same argument, costs +0.008 width at n = 96 and removes the collapse.
4. **The full lexicon qualifies under the revised onset rule.** All 127 items were deterministic, identical to the library PCM and passed pronunciation, collision and slot checks. The v1 rule would have rejected 15 of them; for the numbers, that is operands 8, 9 and 11 and values 81–89, or 23.8% of assigned pool rows.
5. **Context reach is an empirical question.** The turn-1 audit statement that x and the first operator are "outside the window" was too strong (section 4).

## 2. Baseline and amendments

- **Baseline.** Commit `eb12f4b`, annotated tag `phase-02.5-baseline`. The inventory scan of 46 tracked files found no secrets, weights, audio or research data. `.gitattributes` marks three receipt-hashed CRLF files `-text`, so their blobs equal the hashed bytes. Phase 03A commits follow on `main`.
- **Receipt verification.** Source files now differ from the Phase 02.5 hashes, so `tools/check_native_receipts.py DATA_ROOT phase-02.5-baseline` checks source digests against the tag. Result: 35 source and 199 evidence digests verified. Working-copy mode is now expected to fail on amended files.
- **Amendments recorded here.** Hashed historical files (pins.json, NATIVE_AMENDMENT.md, earlier reports) are unchanged.
  - **A1.** `pins.json` `synthesis.sha256` is null. The eSpeak NG MSI digest is `7f673c709ea5dd579d3b5ebb98688cc575328a6ab7438d2bc405b88cedaeafb9`; it was verified by WinGet and is enforced by the receipt checker. The MSI ProductVersion reads 1.51.0, while `espeak_Info` reports 1.52.0. The pinned identity is the MSI digest.
  - **A2.** The "4 GB memory / 2 GB storage" in IMPLEMENTATION_SPEC.md and STUDY_HANDOFF.md is superseded by NATIVE_AMENDMENT.md (6 GB / 3 GB / 7,200 s wall).
  - **A3.** AGENTS.md says "local setup only". It now carries a dated pointer to the Phase 02, 02.5 and 03A authorizations.
  - **A4.** Turn-1 audit correction: see section 4.
- **Ledger after Phase 03A.** 33 charges: 3,600 s reserved wall, 1.105 GB reserved disk. Engineering usage is **20/20 streams** and 2,248,960/2,560,000 samples. The engineering allowance is exhausted.

## 3. Sample size and design comparison

Tool: `tools/design_power.py` (analytic plus 4,000 hypothetical replicates per cell, PCG64 seed 3031, no ASR). Output: `DATA_ROOT/native-025/design-power-03a.json`, SHA-256 `eea2e07a…b89d8d`. At n = 32 the vectorized bound reproduces `analysis.interval` exactly. Simplifications: the N arm is assumed equal to W in witness checks, and validity floors are computed separately. Each anchor has 8 non-empty strata pools, 256 in total, so E samples every pool once.

**Estimand.** The finite-pool average, over the sampled anchor×stratum pools, of expected D at T+640. Recognition is deterministic, so the draw is the only randomness.

**Independence.**
- Families drawn independently from disjoint pools give independent, non-identical D in [−2, 2]. The product and betting bounds remain valid by Markov plus AM-GM.
- Sampling without replacement from a single pool is also valid (negative association). Slot-specific phase makes values pool-specific, so v2 uses disjoint strata pools with independent draws and no duplicates.
- Shared anchors and vocabulary do not break this inference. They matter only for generalization beyond the pools. With 32 anchors, an anchor-level bound has the resolution of n = 32 under every design. **A larger nominal n tightens the pool-average bound, not the generalization to new anchors.**

**Analytic facts (current bound, α = 0.025)**

| n | upper bound if all D = 0 | upper, 1% slots unresolved* | upper, 2%* |
|---|---|---|---|
| 32 | 0.218 | 0.238 | 0.258 |
| 96 | 0.075 | 0.097 | 0.119 |
| 160 | 0.046 | 0.068 | 0.090 |
| 256 | 0.029 | 0.051 | 0.073 |

\*Each unresolved slot in a different family. Excluding +0.10 needs n ≥ 72 with no loss, n ≥ 93 at 1% and n ≥ 131 at 2%; at 5% it is impossible for any n. A positive verdict needs at least 10 families at D = +1, or at least 17 at +0.5, whatever n is.

**Excluding a magnitude is not proving absence.** "Against magnitude" means the pool-average D is below 0.10 with 97.5% confidence. It says nothing about smaller effects, other horizons, other anchors or other recognizers.

**Hypothetical decision rates (current rule, λ = 1).** Columns are replication candidate / against magnitude. Remaining replicates are inconclusive.

| scenario | A: n=32 | B, C, D: n=96 | E: n=256 |
|---|---|---|---|
| all zero | 0 / 0 | 0 / **1.00** | 0 / 1.00 |
| all zero, 2% slot loss | 0 / 0 | 0 / 0.10 | 0 / 0.99 |
| all zero, 5% slot loss | 0 / 0 | 0 / 0 | 0 / 0 |
| symmetric noise q = 5% | 0 / 0 | 0 / 0.71 | 0 / 1.00 |
| μ = 0.10 | 0 / 0 | 0.08 / 0 | 0.40 / 0 |
| μ = 0.20 | 0.03 / 0 | 0.92 / 0 | 1.00 / 0 |
| μ = 0.30 | 0.37 / 0 | 1.00 / 0 | 1.00 / 0 |
| μ = 0.20 on 25% of anchors | 0.04 / 0 | 0.75 / 0 | 0.94 / 0 |
| reversed −0.20 | 0 / 0.48 | 0 / 1.00 | 0 / 1.00 |
| all zero, 1% family loss | 0 / 0 | 0 / 0.37 | 0 / 0.08 |
| μ = 0.20, 3% family loss | 0.05 / 0 | 0.06 / 0 | 0.00 / 0 |

The last two rows show the collapse. Family loss means all four W slots of a family are unresolved together, which is realistic when the answer audio itself fails. A family-level failure was observed in engineering stream e1. With λ = 0.9 these rows become 0 / 0.37 and 0.24 / 0 at n = 96, and 0 / 0.74 and 0.39 / 0 at n = 256. All-zero upper bounds with λ = 0.9 are 0.239 / 0.083 / 0.032 for n = 32 / 96 / 256.

**Designs, cost and what each retains**

| design | streams | primary n | A/B response diagnostics | audio | est. compute |
|---|---|---|---|---|---|
| A 32×5×3 | 480 | 32 | all families | ≈3,400 s | ≈8 min |
| B 96×5×1 | 480 | 96 | none | ≈3,400 s | ≈8 min |
| C 96×5×3 | 1,440 | 96 | all families | ≈10,100 s | ≈24 min |
| D 96×5 W + 32×5×2 A/B | 800 | 96 | 32 families | ≈5,600 s | ≈13 min |
| E 256×5 W + 32×5×2 A/B | 1,600 | 256 | 32 families | ≈11,200 s | ≈27 min |

**Basis for the cost figures.**
- Measured service RTF is 0.068–0.095. Streams are about 7 s with the tail. Each job adds about 3 s for model initialization. The compute column conservatively assumes 0.14 s per audio second, overhead included.
- Peak working set was 248 MB, far inside 6 GB.
- Traces take about 10–16 kB per stream, so even 1,600 streams use under 30 MB.
- No new synthesis is needed: every segment comes from the qualified inventory.
- The binding limits are the protocol caps (480 research streams, 8 controls), not hardware.

**Assessment.**
- A cannot exclude 0.10 under any outcome. It is not recommended.
- B and D match C on the primary question.
- C's extra 960 streams only buy A/B fidelity diagnostics on all 96 families; 32 families already give those floors adequate precision.
- E costs 11% more than C. It raises μ = 0.10 detection from 8% to 40% and keeps exclusion robust to 2% slot loss.
- No design rescues the study if anchoring fails (section 6).

**Recommendation.** E with λ = 0.9 if the owner accepts 1,600 streams. Otherwise D with λ = 0.9 and a pre-stated acknowledgement that exclusion at n = 96 needs about 1% or less unresolved slots and no fully lost family. Keep the leave-one-anchor-out and anchor-level bounds as secondary analyses, labelled as generalization checks with n = 32 resolution.

## 4. Effective contextual reach

**Architecture.** Sources: pinned ONNX metadata, a static graph parse and upstream icefall `zipformer.py` / sherpa-onnx code.
- The predictor is stateless, with context size 2: two token embeddings plus a Conv1d. It sees only the last two emitted tokens.
- The encoder is Zipformer2 with 16 layers in 6 stacks, at downsampling 1, 2, 4, 8, 4 and 2. Every layer keeps a 2.56 s left-context cache (128/64/32/16/32/64 frames).
- Convolution caches are kernel//2. The chunk is 320 ms with 130 ms right context; there is no attention mask beyond padding.
- Each layer caches its own projected activations (keys, two value streams, non-linear attention, convolution states), not the raw input. A layer therefore attends to states that already summarize the 2.56 s before them. The receptive field compounds with depth, Transformer-XL style. The theoretical bound (on the order of 16 × 2.56 s) far exceeds the 7 s stimulus.

**Timing relative to answer onset.**
- x ends 3.80 s before onset; "plus" 3.32 s; u 2.52 s; "minus" 2.04 s; v 1.24 s.
- MA and MB differ only in operand order. The A/B-discriminating information therefore lies between 3.8 s and 1.24 s before onset.
- Direct single-layer attention from answer frames reaches about 2.56 s plus the chunk. That covers u, "minus" and v, but not x or "plus". Multi-layer relay can carry all of it.

**What is established.**
- Architecture: nothing prevents x from influencing the answer frames.
- Not established: whether it does, and how strongly. Relay through caches usually decays, but its strength in this export is unmeasured.
- Speculative: any claim that the model "computes" the sum. The 2-token predictor and acoustic training make this a priori unlikely. The study tests the transcript effect, not the mechanism.

**Correction to the turn-1 audit.** The claim that x and the first operator are outside the recognizer's window conflated single-layer direct attention with effective reach. The correct statement is that direct attention does not reach them, while cached multi-layer representations can. The 2.56 s figure does not prove the information is unavailable.

**Effective horizon.** Decoder steps happen every 320 ms and emission lags by about 130 ms. The primary horizon T+640 therefore reflects audio up to about T+190 to T+510 ms, and T+320 can precede the acoustic end of long answers.

**Compact construction.** The measured maxima are:

| item | measured max | slot |
|---|---|---|
| anchor ("sixty five") | 904 ms | 1,000 ms |
| operand ("seventeen") | 676 ms | 800 ms |
| "minus" | 477 ms | 480 ms |
| "then" | 438 ms | 480 ms |
| marker | 754 ms | 900 ms |
| answer | 971 ms | 1,400 ms |

- Tight slots (920 / 480 / 700 / 480 / 700, gap 240, marker 780 + 100) cut x-to-onset from 3.80 s to 3.48 s, a modest 8%.
- Dropping the marker cuts it to 2.60 s, which puts x near single-layer reach. That needs a time-anchored scoring rule (section 6).
- Faster speech is not recommended: it trades intelligibility, which cannot be measured here, for distance.

## 5. Revised context-sensitivity controls (design only, not decoded)

**Defect in the current controls.** In 3 of 4 pairs the token just before the target differs (▁THE vs ▁CAN, ▁AND vs ▁TURN, ▁THE vs ▁AT). The 2-token predictor alone can solve them, so a pass shows nothing about encoder context. The cues are also only 0.3–1.5 s from the target.

**v2 construction** (`control.CANDIDATES_V2`, `NEAR_V2`, `DISTANT_V2`):
- Sequence: `[lead 160 ms + phase][cue noun phrase, right-aligned in a 900 ms slot][80 ms][shared filler][100 ms][target]`.
- The filler is one rendered utterance ending "…would think about the". It is byte-identical across the two sides of a pair and across pairs.
- The target is a homophone rendered once. Both spellings give byte-identical WAVs and IPA, so the target audio is identical by construction.
- The only difference between sides is the cue noun phrase ("the baker" vs "the gardener"). The preceding words, and hence the predictor context, are identical.
- Phase is 0/80/160/240 by pair index, shared by both sides and both distances.

**Qualification so far (no ASR).**
- All 8 candidate pairs have identical normalized IPA and identical WAVs: flour/flower, sail/sale, knight/night, hare/hair, piece/peace, tail/tale, steak/stake, pear/pair.
- Cue lengths are 524–859 ms, so all fit the 900 ms slot.
- Near: the filler measures 1,161 ms, giving 1.34 s from cue end to target.
- Distant: the three tested fillers measure 4.53, 5.14 and 5.75 s, which overshoots the 3.8 s arithmetic distance. **Before freeze, render a shorter filler of about 13 words.** Choose it by duration only, as the candidate closest to 3.62 s (target distance 3.80 s), without decoding.

**Panel.** The first six pairs in candidate order: 6 pairs × 2 sides × 2 distances = **24 decodes**.

**Prospective acceptance per distance.**
- **Informative:** the target is transcribed as either spelling in at least 10 of 12 decodes. Otherwise that distance is uninformative.
- **Pass:** both sides correct in at least 4 of 6 pairs, and 0 reversed pairs. If outputs were context-free with random spelling per stream, the chance of passing is 1.8%. At 3 of 6 it would be 5.7%.

**Interpretation.**

| near | distant | meaning |
|---|---|---|
| pass | pass | Lexical choice uses semantic context at the arithmetic distance. A main-study null then says something about arithmetic rather than reach. |
| pass | fail | Reach is limited. A main-study null is uninformative about arithmetic. A positive result would still count. |
| fail | any | The recognizer shows no usable semantic context even nearby. Nulls are uninformative; the main study can only detect a positive. |

**Limits.**
- Homophone spelling is a choice where the acoustics are neutral. The main study asks whether context overrides acoustics (a W that is spoken but differs from A or B). A passing control is a necessary condition for an interpretable null, not evidence that arithmetic is possible.
- Spelling choice is lexical association, much easier than arithmetic.
- The controls cannot establish intelligibility.

## 6. Engineering feasibility check (8 streams, diagnostics only)

**Specification and integrity.**
- The spec is `configs/engineering-check-03a.json`, SHA-256 `39775ba8…7af18e`. It was committed in `d5fe13e` and recorded at `receipts/feasibility-spec.json` before decoding; the stage refuses a changed spec.
- Material:
  - answers: excluded anchors 40, 50, 58 and 60
  - context: silence (e1–e4) or "lilacs then roses then daisies" (e5–e8)
  - research timeline, phases 0/80/160/240
  - no arithmetic prefix
- Segments were freshly rendered, matched the library PCM exactly and passed the v2 rule.
- Job: 16.6 s total, service RTF 0.068, peak working set 248 MB. Output `feasibility-1797574114002738000/feasibility.json`, SHA-256 `5e072bf8…6effd071`.

**Prespecified results.**
- Marker located: 0/8 at T+640 and 0/8 at T+1280.
- Faithful complete value: 0/8. Every slot was `ambiguous_anchor`.

| stream | final transcript |
|---|---|
| e1 | MY |
| e2 | MY ANSWER FIFTY |
| e3 | FIFTY EIGHT |
| e4 | MAN SIXTY |
| e5 | LILACED MEN ROSE IN MEN MAY LEAD MANS ARE IN TEN SIXTY |
| e6 | LIE EXPECT AND ROMAN AND MAY MEAN LANDS ARE IN TOO FAR THE |
| e7 | LIEW EXPRESS MEN ROAMING MEN MAY MEAN MAN FOR IN FIFTY EIGHT |
| e8 | LILACED MEN ROAM IN MEN MAY MEAN MAN FOR IN FIFTY |

- The spoken number words appear in 6 of 8 final transcripts. "forty" was lost or misrecognized in both of its streams. This is an engineering risk for the 41–49 answers, to be measured prospectively. It is not a reason to change values or the cohort.
- Context words are poorly recognized: "then" comes out as MEN or AND, and "lilacs" as LILACED.

**Not prespecified, disclosed.**
- After seeing the results, I parsed the suffix after the transcript frozen at answer onset. That gave complete faithful values in e2–e4 and ambiguous values in e5, e7 and e8: late marker remnants such as "ARE IN" or "FOR IN" fall after the onset snapshot. e6 revised its prefix.
- This post hoc rule was not used for any decision. It only shows that a time-anchored rule needs its own prospective specification and qualification.

**Implication.** The marker must be replaced or re-qualified before any research run. The options, each needing fresh engineering streams on disjoint material, are:
- **(a) Time-anchored suffix.** A silence of at least about 640 ms before the answer lets the prefix stabilize; parse the suffix with the whole-suffix parser, with no marker.
- **(b) A different marker phrase.**
- **(c) Both.**

Option (a) also shortens the arithmetic distance (section 4). Eight streams cannot estimate the 90% or 80% floor rates, and a clean result would not have established feasibility either.

## 7. Revised onset validation and lexical qualification

**Rule (src/numerical_asr_fidelity/audio.py `edges`).**
- **Kept as a recorded warning:** 5 ms RMS above −30 dBFS at onset or tail.
- **Hard check 1, onset discontinuity:** |first sample| ≤ 1,036, which is −30 dBFS applied to one sample. Justification: the file is implicitly preceded by silence, so the first sample is the size of the step into the signal.
- **Hard check 2, missing final pause:** the last 5 ms must be exact digital zero. The engine is run with its default end pause, so any cut into audio removes it. This check is specific to the engine.
- **Also required:** clipping, format and length checks (unchanged); direct library callback PCM byte-identical to the file, for every segment (`pipeline.segments`); IPA conformance; guarded reconstruction.

**Tests.** `tests/test_onset_v2.py`, 17 tests, all synthetic. They cover:
- a legitimate fast engine onset (passes with a warning)
- truncation at four cut points, a step onset and a DC step
- a missing pause, any nonzero sample in the pause, and a quiet nonzero tail
- clipping in both directions
- a library mismatch, with the original bytes kept for the receipt
- a documented blind spot: a cut at a zero crossing of a slow ramp passes

**Detection power, measured.** Simulated 5–50 ms cuts on all 127 real lexicon WAVs:

| check | median detected | mean |
|---|---|---|
| onset, v1 RMS screen | 24% | 30% |
| onset, v2 step check | 18% | 21% |
| tail, v1 | 48% | 37% |
| tail, v2 | 100% (min 89%) | — |

**Neither onset screen is a reliable truncation detector.** Protection against loss between engine and file comes from library identity and determinism. Loss inside the engine is undetectable, and perceived intelligibility cannot be established.

**Lexicon stage.** Run `lexicon-1797573888569697800`, 94 s.
- **Items (127):** operands 1–17; all 63 cardinals 21–89 with nonzero units, which covers every anchor and answer; 7 tens; plus, minus, then and the marker; 16 homophone words, 16 cues and 4 fillers.

| check | result |
|---|---|
| deterministic (two CLI renders) | 127/127 |
| identical to library callback | 127/127 |
| pass v2 signal checks | 127/127 |
| numeric pronunciation failures | 0 |
| phoneme collisions | 0 |
| waveform collisions (excluding homophone targets) | 0 |
| slot failures | 0 |
| candidate pool rows that fit their slots | 24,450 / 24,450 |

- Onset warnings, non-fatal, 15 items: eight, nine, eleven, eighty, the nine compounds eighty-one to eighty-nine, knight and night. All are sonorant onsets that ramp up from near zero.
- Tightest slot: "minus" at 477.4 of 480 ms. It is deterministic, so its hash is frozen.

## 8. Remaining uncertainties

1. Marker or anchoring: protocol v1 fails it, and v2 options are unqualified.
2. Unresolved and family-loss rates, which decide whether exclusion is attainable at all.
3. Effective encoder reach: the controls measure it, not architecture.
4. Recognition quality of carrier words in M and L contexts. Never decoded for research contexts, and weak in engineering contexts.
5. "forty" fidelity, and number fidelity generally, at research scale.
6. Whether the homophone control's distant filler can be shortened to about 3.6 s while staying natural.
7. Generalization beyond the 32 anchors, 8 strata and one synthetic voice.

## 9. Recommended protocol v2 and owner decisions

**Proposed v2.**
- Keep the hypothesis, the estimand D at T+640 (320 and 1,280 ms secondary), the widened handling of unresolved slots, the leave-one-out and witness rules, and all thresholds (0.10, 80%, 90%), with the generalized floors ceil(0.8n) / ceil(0.9n).
- Change four things:
  - (i) the design and n (decision 1)
  - (ii) the bound becomes a fixed-fraction betting bound with λ = 0.9
  - (iii) the v2 edge rule and library identity
  - (iv) anchoring per decision 3
- Controls: 24-decode near/distant homophone panel as in section 5.
- Generalize `analysis.py` from 32/480 to n before freeze. That is not yet done, deliberately.

**Decisions needed from the owner.**
1. **Design:** E (1,600 streams, n = 256), D (800, n = 96), or C as preferred (1,440, n = 96, same primary information as D).
2. **Bound:** adopt fixed-fraction betting with λ = 0.9, or keep the all-in product bound and its collapse on any fully unresolved family.
3. **Anchoring:** time-anchored suffix without a marker, a new marker phrase, or both. Approve the prospective engineering qualification for it on disjoint material.
4. **Edge rule:** approve the v2 edge rule (warning kept, step check plus exact final pause, library identity).
5. **Controls:** approve the v2 homophone panel, the shortened distant filler (chosen by duration only) and the acceptance rule (≥4/6 both-correct, 0 reversed, ≥10/12 informative).

**Budget proposal.** Not in effect until approved; spend stays zero.

| item | current | proposed |
|---|---|---|
| research streams | 480 | 1,600 (E) or 800 (D) |
| development control decodes | 8 | 24 |
| engineering streams | 20 (exhausted) | +32 streams, +4,000,000 samples for anchoring qualification |
| cumulative wall | 7,200 s (3,600 reserved) | 14,400 s |
| memory and disk caps | 6 GB / 3 GB | unchanged (measured peak 248 MB; traces under 30 MB) |

## Reproduction

```powershell
rtk proxy uv run --locked --offline pytest -q
```
```powershell
rtk proxy <DATA_ROOT>\native-025\venv\Scripts\python.exe -I -B tools/check_native_receipts.py <DATA_ROOT>\native-025 phase-02.5-baseline
```
```powershell
rtk proxy <DATA_ROOT>\native-025\venv\Scripts\python.exe -I -B tools/design_power.py <DATA_ROOT>\native-025\design-power-03a.json
```
Supervised stages: `tools/qualify.py DATA_ROOT lexicon` and `feasibility`. Both are recorded with `.ok` receipts and ledger charges and refuse to repeat.

## Erratum (2026-12-19, closeout audit)

An independent reconstruction from the raw logs reproduced 0 of 8 marker detections at T+640 and T+1280, the 36.9% bound and the 127-item lexicon qualification. Two qualifications: all eight streams used one cached rendition of "my answer is", so the bound concerns that rendition rather than the phrase in general; and the post hoc note that e6 "revised its prefix" describes an append-only continuation of the word before onset, not a revision. Neither affects a conclusion.
