# Phase 03B report: protocol v2 implementation and answer-slot qualification

**Verdict: protocol v2 is not ready for freeze.**
- The timing-anchored answer slot qualified as an attribution method under the prespecified screen.
- The recognizer's numeral fidelity failed its prespecified feasibility criterion: 8 of 14 correct at T+1280, against 12 required.
- At the unresolved rates observed, simulation gives Design E essentially no chance of a decisive result, even for an effect of 0.5.

**Recommendation.**
- Do not run the 1,600 streams in the current configuration (pinned Zipformer, eSpeak voice).
- Either terminate this investigation, or open a narrowly scoped redesign of the speech source with a cheap fidelity gate first (section 9).

**Not done.** The protocol is not frozen. No seed was drawn and no research family selected. No control or research stream was decoded. Spend: zero; nothing was pushed or uploaded; CPI is untouched.

## 1. Implementation status

| area | state |
|---|---|
| Design E sampling, ids, order, A/B subset (`design.py`) | implemented, tested with fabricated keys |
| Evaluator for any n, betting bound λ = 0.9, anchor-level secondary analyses, cluster bootstrap (`analysis.py`) | implemented, tested |
| Answer-slot extractors: timing, keyword (`slot.py`); classification (`answerslot.py`) | implemented, qualified (section 4) |
| v2 composition, silent negatives, family builder, independent reconstruction (`audio.py`) | implemented, tested |
| Control v2 builder and filler rule (`control.py`) | implemented; material qualified, not decoded |
| Resource ceilings by workload, per-stream reservation (`limits.py`, `pipeline.py`) | implemented, tested |
| Research execution entry point | deliberately absent until freeze |

Tests: 110 passed, 1 skipped. The skipped test needs numpy, which is not in the dev venv; it was run separately in the pinned native venv and passes. Phase 02.5 receipts still verify against tag `phase-02.5-baseline`.

## 2. Design E corrections

**Mirror pools.**
- Swapping u and v maps stratum (A,A,t) onto (B,B,t), and (A,B,t) onto (B,A,t). The five context stimuli are identical; only the A/B labels swap, and D is invariant (`test_mirror_leaves_d_unchanged`).
- The 256 labelled pools are therefore 128 mirror pairs over 12,225 distinct problems.
- With one independent draw per labelled pool, a mirror pair yields the same problem with probability 1/|pool|. Pool sizes run from 18 to 318. P(at least one duplicated problem) = **0.87**, with 1.98 expected.

**Implemented sampling (needs owner confirmation).** Same 256 families and 1,600 streams:
- 128 orientation-free pools, one per anchor × {W closer to the larger or the smaller correct answer} × {near, far}.
- Two problems drawn per pool by simple random sampling without replacement.
- Canonical orientation u > v, so A is the larger correct answer. The witness rule therefore reads "toward the larger" and "toward the smaller".

**Identifiers and domain separation.**
- Pool id: `x31-larger-far`. Family id: `naf02|x31-larger-far|d0`. Stream id: `<family>|<arm>|<response>`. Storage key: `|` replaced by `_` (Windows-safe, reversible).
- Draw HMAC message: `naf02-draw|<pool>|<k>|<counter>`. Order key: HMAC of `naf02-order|<stream id>`.
- The v1 messages (`family|x|counter`, `order|x|arm|response`) used the anchor alone and would have collided across eight families per anchor.
- Tests: 1,600 distinct order keys; identical pool contents under different ids give different draws.

**Phases.** Latin rotation over the 4 blocks × 8 anchors:
- each anchor's four pools use all four phases;
- each class gets each phase 8 times;
- both draws in a pool share the pool's phase.

**A/B diagnostic families (prespecified, `design.diagnostic_slots`).** One per anchor:
- class index = anchor rank within its block mod 4;
- draw index = rank div 4.

This gives 8 per class, 8 per phase and 16 per draw index. It is fixed before any seed.

**Estimand and independence.**
- θ = (1/128) Σ over pools of the mean of D(problem, pool phase) across the pool's problems.
- Pools are drawn independently.
- Within a pool, the two draws are a simple random sample with one value function (same phase). Their D values, and their widened bounds, are negatively associated (Joag-Dev & Proschan 1983: permutation distributions). E∏F_i ≤ ∏E F_i therefore holds for the non-negative increasing betting factors, and the bound in section 3 stays valid.
- Independent draws from labelled mirror pools would also be valid, but they waste streams on duplicates.

**Generalization.**
- The confidence statement covers the 128 designed pools, at their phases, for this voice, recognizer and timeline.
- Generalizing to new anchors has the resolution of 32 clusters. It is reported as secondary: an anchor-level bound and leave-one-anchor-out.
- Nothing supports generalization to other voices, speakers, recognizers or layouts.

**Other v1 assumptions removed.** The 32 and 480 hardcodes are gone from the evaluator, LOO, bootstrap, validity, ledger caps and stream ids. The validity floors now take n.

## 3. Statistical verification

**Method.** Lower bound L = inf{m : Σ log(1 + λ(x_i − m)/(2 + m)) < log 40}, with λ = 0.9, D ∈ [−2, 2], α = 0.025 per side.
- If L > μ̄, then K(μ̄) ≥ log 40, because K is non-increasing in m.
- Markov gives P(∏F_i ≥ 40) ≤ E∏F_i / 40.
- With independence or negative association, E∏F_i ≤ ∏(1 + λ(μ_i − μ̄)/(2 + μ̄)) ≤ 1 by AM-GM.
- So coverage holds for independent, non-identically distributed bounded observations with no distributional assumption.
- Widened bounds: lo_i ≤ D_i, so the bound on lo is conservative for D. The same holds for hi.

**Numerical stability and endpoints.**
- Every factor is at least 1 − λ = 0.1 > 0.
- Bisection on (−2, 2) for 200 iterations; λ = 1 reproduces the v1 closed form.
- All observations −2 gives L = −2. Bounds are monotone in the data and mirror-symmetric under reversal.
- One fully unresolved family at n = 96: v1 gives (−2, 2); v2 gives (−0.135, 0.135).

**Monte Carlo coverage, λ = 0.9, 20,000 replicates.** One-sided miss rates, target ≤ 0.025:

| check | lower | upper |
|---|---|---|
| independent non-identical, n = 64 | 0.0003 | 0 |
| two-per-pool SRS, n = 256 | 0 | 0 |
| edge-heavy, n = 100 | 0 | 0 |

The method is conservative. Tests repeat smaller versions.

**Correction to Phase 03A.** "Design A cannot exclude +0.10 under any outcome" was wrong. A excludes it only when outcomes are sufficiently reversed: 64% under a reversed effect of −0.20 with λ = 0.9 (48% with λ = 1). Under all-zero or positive outcomes it cannot.

**λ = 0.9 throughout.** Tool `tools/design_power_v2.py`, seed 30302, 4,000 replicates; output `design-power-03b.json`, SHA-256 `a3cf3657…37eafe`.
- r = unresolved rate per W context slot; f = no-context (N) fidelity.
- "Conditional" means the rule is applied with validity ignored. "Overall" means validity floors are applied first.
- Overall cells read invalid / valid-replication / valid-against.

| scenario | A conditional | A overall | E conditional | E overall |
|---|---|---|---|---|
| ideal, all D = 0 | 0 / 0 | 0 / 0 / 0 | 0 / **1.00** | 0 / 0 / 1.00 |
| ideal, μ = 0.10 | 0 / 0 | 0 / 0 / 0 | 0.48 / 0 | 0 / 0.48 / 0 |
| ideal, μ = 0.20 | 0.05 / 0 | 0 / 0.05 / 0 | 1.00 / 0 | 0 / 1.00 / 0 |
| reversed −0.20 | 0 / 0.64 | 0 / 0 / 0.64 | 0 / 1.00 | 0 / 0 / 1.00 |
| r 2%, f 0.95, all zero | 0 / 0 | 0 / 0 / 0 | 0 / 0.99 | 0 / 0 / 0.99 |
| r 2%, f 0.95, 1% family loss, all zero | 0 / 0 | 0 / 0 / 0 | 0 / 0.24 | 0 / 0 / 0.24 |
| r 10%, f 0.90, μ = 0.20 | 0 / 0 | 0.04 / 0 / 0 | 0 / 0 | 0 / 0 / 0 |
| r 25%, f 0.80, μ = 0.30 | 0 / 0 | 0.68 / 0 / 0 | 0 / 0 | 0.56 / 0 / 0 |
| **observed-like r 43%, f 0.80, μ = 0.30** | 0 / 0 | 0.83 / 0 / 0 | 0 / 0 | **0.63 / 0 / 0** |
| observed-like r 43%, f 0.95, μ = 0.50 | 0 / 0 | 0.58 / 0 / 0 | 0 / 0 | 0.19 / 0 / 0 |

- Design D (n = 96) lies between A and E. At λ = 0.9 its ideal all-zero upper bound is 0.083; A's is 0.239 and E's 0.032.
- With 2% unresolved slots, E remains decisive. At 10% or more, no design reaches any decision. Validity failures add to that once N fidelity or attributability fall.

## 4. Answer-slot qualification: 32 engineering streams

**Specification and integrity.**
- Spec `configs/answerslot-03b.json`, SHA-256 `9f943091…885e1b`. Committed in `c81e4ad` and recorded at `receipts/answerslot-spec.json` before decoding; the stage refuses a changed spec.
- Run `answerslot-1797577642202572100`, 66 s. Output `answerslot.json`, SHA-256 `0cf68f74…10cc55`; manifest `24a8df24…c12ad`.
- 3,632,320 samples (≤ 4,000,000). Service RTF 0.083.

**Material.**
- Numeric "then" lists that start with an excluded anchor (40, 50, 58 or 60). No plus/minus.
- Each numeric list ends on an operand that is a prefix-neighbour of the answer: six/sixty, seven/seventy, four/forty and so on.
- Non-numeric lists ("lilacs then roses/daisies…") and silence.
- Simple answers (fifteen, seventy, thirty, twelve, eighty) and compound answers. Phases cycled.
- Silent-answer negatives matched byte for byte on prefix, onset and endpoint.
- Both methods keep the v1 timeline: answer onset 4,960 ms + phase.
  - **Timing** leaves 1,240 ms silent between the context and the answer.
  - **Keyword** speaks "the answer is" in the marker slot.

**Prespecified verdict.**

| | timing (A) | keyword (B) |
|---|---|---|
| Q1: false numeric extraction in negatives (640 and 1,280 ms) | **0/6** ✓ | 0/4 ✓ |
| Q2: misattributed preceding numeral (640 and 1,280 ms) | **0/14** ✓ | 0/8 ✓ |
| Q3: attributable slot at 640 ms (needs ≥ 90%) | **13/14** ✓ (needs 13) | 3/8 ✗ (needs 8) |
| Q4: correct numeral at 1,280 ms (needs ≥ 80%) | **8/14** ✗ (needs 12) | 0/8 ✗ |
| qualifies (Q1, Q2, Q3) | **yes**, selected | no |

**The five quantities, timing, at 320 / 640 / 1,280 ms.**
- Present streams (n = 14):
  - correct: 3 / 9 / 8
  - incorrect but attributable: 5 / 0 / 0. All at 320 ms are truncated compounds such as "sixty" for "sixty one", completed by 640 ms.
  - missing or ambiguous: 6 / 5 / 6
  - misattributed: 0 / 0 / 0
  - position (attributable) at 640 ms: 13
- Negatives: 6/6 empty at every horizon. Nothing spoken before onset surfaced after it.

**Timing failures, with raw transcripts.**

| stream | spoken | context | slot or outcome |
|---|---|---|---|
| A03 | forty seven | numeric | "the salmon" |
| A04 | eighty six | numeric, ends "eight" | "hundred eighty six" |
| A05 | thirty four | numeric, ends "three" | "hundred thirty four" |
| A06 | fifteen | numeric | correct at 640 ms, then "fifteen twenty" by 1,280 ms; "FIVE HUNDRED" had been emitted during the silent gap |
| A10 | thirty | non-numeric | "TORVY": appended without a word boundary to the pre-onset "TO", so correctly unattributable |
| A11 | eighty one | non-numeric | "may be one in" |

By context, correct at 1,280 ms:

| context | correct |
|---|---|
| silence | 3/3 |
| non-numeric | 2/4 |
| numeric | 3/7 |

The parser never turned these into a wrong value. "Hundred …" and non-numeric slots are unresolved, which is the conservative behaviour.

**Keyword failures.**
- The marker was lost or misheard in 5 of 8 streams ("WELL", "AYE", "…MUSIC SEVENTY TWO", "…LEADER IN TWENTY SIX").
- Where it was heard, the number usually was not ("THE ANSWER IS FAR BE FREE").

**Interpretation.**
- Timing anchoring works as an attribution rule. With a 1,240 ms silent gap, nothing from pre-onset speech surfaced after onset in the 6 silent negatives, and no present stream had a context numeral in its slot. Your preference is supported over the spoken marker.
- The limiting factor is recognition of synthetic numerals, especially after numeric context. Two behaviours in particular:
  - "hundred" insertions are consistent with the 2-token predictor reading "eight … eighty six" as one number;
  - emissions during silence.
- **Replacement validity criterion (v2).** In each W context arm, at least ceil(0.9n) slots must be attributable at T+640: a clean boundary plus some post-onset output (`analysis.attributable`). This replaces "marker located". It is a position criterion, not an accuracy criterion; accuracy remains the separate N-fidelity floor.
- **Limits.**
  - 13/14 has a 97.5% lower bound of 66%, so passing Q3 screens out gross failure only.
  - The spec's non-operative note misstates the 14/14 lower bound as 79%; the correct value is 77%. The spec is hashed and was not edited.
  - Q4 pooled all contexts as specified. The silence-context subset that corresponds to the research N arm was 3/3, which is too small to rely on.
  - These outcomes were not used to change any parser, threshold or value.

## 5. Revised context-sensitivity panel (prepared, not decoded)

**Run.** `controlmaterial-1797577849738120400`, 22 s, no decoding, no stream charges. Six pairs:

| pair | cues |
|---|---|
| flour/flower | the baker / the gardener |
| sail/sale | the sailor / the shopkeeper |
| knight/night | the king / the astronomer |
| hare/hair | the hunter / the barber |
| piece/peace | the chess player / the diplomat |
| tail/tale | the vet / the storyteller |

**Checks that passed.**
- Rendering was deterministic, matched the library PCM and passed the v2 edge rule.
- Both spellings give identical IPA and identical PCM.
- Both spellings are representable in the 500-piece vocabulary.
- Cues are 524–859 ms, within the 900 ms right-aligned cue slot.
- Within each pair, both sides have identical filler and target PCM from the end of the cue slot, identical timing and the same phase (80 × (pair mod 4)). The target is also identical across distances.
- All 24 clips are at most 6.8 s.

**Distant filler.**
- The Phase 03A fillers were rejected: too long, and "evening" primes "night".
- Five neutral candidates passed a coded linguistic screen: no number words or number homophones (to, for, won, ate…), no time-of-day words, no panel words or associates, all ending "…would think about the".
- Selected by duration only: "said that when everything else was finally done he would think about the", 3,608 ms.
- Cue-slot end to target onset is **3,800 ms**, equal to x-slot end to answer onset in the finalized arithmetic layout. Removing the marker did not change the timeline.
- Near filler "would think about the": 1,360 ms, comparable to v-slot end to answer onset (1,240 ms).

**Acceptance (per distance), retained.**
- informative in at least 10/12 decodes (either spelling transcribed);
- at least 4/6 pairs with both sides correct;
- 0 reversed pairs.

**Chance assumptions.**
- If each side independently chooses spelling 1 with probability π, then P(pair correct) = P(pair reversed) = π(1 − π) ≤ 1/4. The worst case, π = 1/2, gives a false pass of **1.8%**.
- Identical target audio makes the two sides positively dependent, which lowers it.
- Under the most adversarial symmetric null, where cue-induced acoustic perturbation alone makes correct and reversed each as likely as c ≤ 1/2, the maximum is **3.3%** (at c ≈ 0.38).

**Prespecified consequences.**

| near | distant | consequence |
|---|---|---|
| pass | pass | Lexical choice uses context at the arithmetic distance. A main-study null speaks to arithmetic rather than reach. |
| pass | fail | Reach is unestablished beyond about 1.4 s. A null is uninformative about arithmetic; a positive still counts. |
| fail | pass | Inconsistent. Report it; no reach claim. |
| fail | fail | No usable semantic context shown. Nulls are uninformative. |
| either distance uninformative | — | That distance supports no claim. |

A failed distant control is not evidence of a hard memory limit.

**Token histories.**
- Identical audio does not guarantee identical recognized tokens.
- At execution, the displayed text before the target onset will be recorded for every control. Token-level output will also be recorded if the pinned sherpa-onnx result exposes it; that is not yet verified.

## 6. Resource feasibility (Design E, finalized construction)

| item | basis | amount |
|---|---|---|
| research audio | 1,600 × (4,960 + mean phase 120 + mean padded answer 786 + 1,280 ms) | ≈ 11,430 s; ceiling 12,608 s |
| decoding | measured service RTF 0.083 | ≈ 950 s |
| composition, I/O, ledger replay | ≈ 0.1 s per stream; ledger replay measured at 0.16 ms per entry, quadratic | ≈ 400 s |
| controls (24 × ≤ 6.8 s) | | < 30 s |
| proposed job wall caps | research 3,600 s; controls 300 s; analysis 300 s | 4,200 s |
| wall ledger | 4,200 s reserved so far + 4,200 proposed | 8,400 of 14,400 s; 6,000 s contingency |
| research disk reservation | 1,600 × (253,952 B stream + 4,096 B ledger page) | 413 MB |
| controls and job space reservations | 6 MB + 3 × 30 MB | 96 MB |
| disk ledger | 1.165 GB used + 0.51 GB | ≈ 1.68 of 3 GB |
| traces | measured 11–16 kB logs plus ≈ 28 kB timing rows per stream, 4 kB pages | ≈ 70–80 MB actual |
| composite audio | not stored; hashes and segment cache only (storing would add ≈ 365 MB) | 0 |
| memory | peak working set 248 MB | 6 GB cap |
| engineering | Phase 03B used 3,632,320 samples | 52/52 streams; 5,881,280 / 6,560,000 samples |

**Inefficiencies resolved.**
- **Shared audio cap.** Research and controls shared one 3,840 s cap, below E's 11,430 s. The ceilings are now separate:

| workload | streams | longest stream | cumulative audio |
|---|---|---|---|
| engineering | 52 | 8 s | 6,560,000 samples |
| controls | 24 | 8 s | 192 s |
| research | 1,600 | 7.88 s | 12,608 s |

- **Per-stream reservation.** It was 1 MB, sized to a 750 kB log quota. The old figure would have reserved 1.61 GB and taken the ledger to about 2.89 GB, 96% of the ceiling, with no contingency. It is now sized to the worst case of a 196,608 B log quota plus timing rows. A stream whose log exceeds that fails closed.

**Disk ceiling.** "3 GB additional storage" and the "3 GB cumulative ceiling" read differently. The stricter reading, 3 GB cumulative, is kept, and the plan fits it.

## 7. Remaining limitations

1. Numeral fidelity of this recognizer on this voice is the binding constraint. The roughly 43% unresolved rate in numeric contexts comes from 7 streams and is very uncertain, but the simulation shows the study fails well below it: at 10% unresolved, no decision is reached.
2. The answer-slot qualification is small. Research floors would have to be met in the main run itself.
3. The mirror-pool resampling changes the approved sampling description. It needs your confirmation.
4. Control token histories may only be available as displayed text.
5. Generalization is limited to the designed pools, one synthetic voice, one recognizer and one timeline.

## 8. Readiness for freeze

**Not ready.** Freeze would require a speech source and context construction under which W context slots are resolved at about 98% or more and N fidelity is about 95% or more. That is the level at which E is decisive (section 3). The observed figures are far from it, and no recognizer change is authorized.

## 9. Recommendation and owner decisions

1. **Terminate or redesign.** In the current configuration the experiment would almost certainly be inconclusive or invalid, whatever the true effect. I recommend not executing it.
   - If the question remains worth pursuing, open a narrow redesign phase.
   - Change only the speech source, for example a higher-fidelity local voice or recorded speech. Any new acquisition would need your authorization.
   - Gate it with a prespecified fidelity screen on disjoint engineering material. Suggested thresholds: at least 98% resolved W-slot numerals in numeric contexts and at least 95% no-context fidelity, with a sample size large enough for those bounds to mean something.
   - If it fails, terminate.
2. **Sampling correction.** Confirm 128 orientation-free pools × 2 draws without replacement, replacing 256 labelled pools × 1 draw.
3. **Answer slot.** Adopt timing anchoring (A) with the attributable-slot validity criterion, conditional on decision 1.
4. **Controls.** Confirm the prepared panel, the distant filler and the consequence matrix. The panel is not to be run unless the main study goes ahead.
5. **Disk ceiling.** Confirm whether the approval means 3 GB cumulative (as implemented) or 6 GB.

## Reproduction

```powershell
rtk proxy uv run --locked --offline pytest -q
```
```powershell
rtk proxy <DATA_ROOT>\native-025\venv\Scripts\python.exe -I -B tools/check_native_receipts.py <DATA_ROOT>\native-025 phase-02.5-baseline
```
```powershell
rtk proxy <DATA_ROOT>\native-025\venv\Scripts\python.exe -I -B tools/design_power_v2.py <DATA_ROOT>\native-025\design-power-03b.json
```
Stages: `tools/qualify.py DATA_ROOT answerslot` and `controlmaterial`. Each is recorded with an `.ok` receipt, a ledger charge and a refusal to repeat.
