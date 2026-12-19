# Phase 05A report: Stage A degradation calibration and counting-sequence qualification

**Result: no recognizer passed. Recommendation: close the degradation line.**
- Whisper small.en, Qwen3-ASR-0.6B and Canary-Qwen-2.5B all calibrated cleanly.
- All three then failed the counting positive control.
- Across the 1,536 degraded counting and scrambled streams of the three recognizers (512 each), the expected counting value (A or B) appeared **0 times**. The 384 clean streams also gave 0.

**The failure does not mean the same thing for each recognizer.**
- **Whisper.** Degraded answers occurred: 65 errors in the 256 counting-arm streams. None became the sequence's expected value; all were omissions or unrelated output. This bounds Whisper's capture rate among degraded counting answers below 4.6% (one-sided 95%). That is under the 10-point minimum meaningful effect.
- **Qwen and Canary.** The control had almost nothing to act on. A context before the answer protected it: at the same answer-referenced SNR their in-context answers were essentially undegraded (Qwen 1 error in 256 counting-arm streams, Canary 0). For these two systems Stage A found that the no-context calibration did not transfer to context streams. It did not measure susceptibility to a counting prior.

**What this does and does not establish.** A failed counting control shows insufficient demonstrated sensitivity for this investigation. It does not establish that arithmetic processing is impossible. Stage B was not executed. The research cohort was not drawn. Nothing was published. CPI was not touched. Spend was zero.

The Phase 04 erratum, dated 2026-12-19, is appended to `docs/PHASE_04_REPORT.md`.

## 1. Protocol and freeze

- **Protocol.** `configs/phase05a-stage-a.json` was written by `tools/phase05a_spec.py`.
- **Freeze.** It was committed in `0725689` before any Phase 05A synthesis or decoding. SHA-256 `71456efd5a744cc723d9d05f4c59511184b301f151422668375096b8d85e3945`, receipt `phase05a/receipts/protocol.json`.
- **Code.** `src/numerical_asr_fidelity/phase05a.py` holds the material, layout, mixing, extraction, calibration and gate. The tools are `tools/phase05a_{spec,simulate,synth,decode,kaggle,analyze}.py`.
- **Recognizers.** Revisions, backends, precision, devices, prompts and greedy settings are unchanged from Phase 04. Whisper and Qwen ran fp32 on the local CPU; Canary ran fp32 on a Kaggle T4.
- **Runs.** One run per input instead of two, because Phase 04 reproduced 432 of 432 decodes exactly. No other backend or precision changes.
- **Material.**
  - Fresh Kokoro renders (sid 3, speed 1.2) of 79 numbers. None comes from Phase 04, CPI, human recordings or the research cohort.
  - 32 counting families: W has units 3–7; A = W−2 and B = W+2 share W's decade.
  - 24 calibration numbers, disjoint from every W.
  - Kokoro's two renders differed for all 79 numbers (not bit-deterministic). The first render is canonical and its SHA-256 is recorded in `receipts/segments.json`.
- **Layout.**
  - Context slots of 1,000 ms (longest number 833 ms), right-aligned.
  - The answer onset is 1,240 ms after the last context number, offset by one of 4 phases.
  - From the end of the last context slot onwards, all four arms are byte-identical: answer, noise, timing and length. CA/SA and CB/SB carry the same speech samples.
- **Noise.** Stationary speech-shaped noise matched to the pooled long-term spectrum of all Phase 05A numbers.
  - 352 frozen tokens, each with a seed from a label hash. Keys never contain the arm.
  - A +30 dB bed runs over the whole clip.
  - The masker covers the answer ±300 ms with 20 ms raised-cosine ramps, starting ≥ 920 ms after the last context word.
  - SNR is referenced to the answer's active RMS.
  - Every clip was rebuilt independently with numpy: maximum difference 0 LSB in all 2,208 clips. Clipping never occurred.
  - Achieved SNR in counting clips, by primary level: Whisper −3.03 (−3.57 to −2.34), Qwen −2.53 (−3.07 to −1.84), Canary +0.47 (−0.07 to +1.16).
- **Thresholds fixed before decoding.**
  - Calibration rule: logistic fit with fallback.
  - Minimum meaningful counting capture: 0.10.
  - G1–G3, with Holm correction over 3 recognizers.
  - Nothing was changed after any output.

## 2. Calibration (no-context answers, shared physical SNR)

Accuracy is the fraction of 24 numbers transcribed exactly. Bed-only ("clean") accuracy was 24 of 24 for every recognizer.

| SNR (dB) | +6 | +2 | −2 | −6 | −10 | −14 | −18 | SNR70 [95% CI] | primary | rule |
|---|---|---|---|---|---|---|---|---|---|---|
| Whisper small.en | 1.00 | 1.00 | 0.79 | 0.25 | 0 | 0 | 0 | −3.0 [−4.2, −2.0] | −3.0 | fit (slope z 5.3) |
| Qwen3-ASR-0.6B | 1.00 | 0.96 | 0.79 | 0.21 | 0 | 0 | 0 | −2.6 [−4.1, −1.2] | −2.5 | fit (z 5.5) |
| Canary-Qwen-2.5B | 0.96 | 0.83 | 0.38 | 0 | 0 | 0 | 0 | +0.7 [−0.8, +2.4] | +0.5 | fit (z 5.6) |

**Fitted accuracy at the other recognizers' primary levels (shared physical SNR)**

| at | −3.0 dB | −2.5 dB | +0.5 dB |
|---|---|---|---|
| Whisper | 0.70 | 0.77 | 0.97 |
| Qwen | 0.63 | 0.71 | 0.95 |
| Canary | 0.20 | 0.25 | 0.67 |

- Canary needs about 3.5 dB more SNR than the other two to reach 70%. The counting comparisons are therefore accuracy-matched (section 3), not physically matched.
- **Degraded no-context errors were mostly not numbers.** At −6 dB and below:
  - Whisper mostly output "you";
  - Qwen output nothing or a word;
  - Canary output nothing or echoed its prompt ("Transcript the following").
  - Across the 3 × 192 calibration decodes, a wrong complete number appeared in only 8 transcripts and an incomplete number in 5.
- Stationary speech-shaped noise mainly erased the answer rather than making it ambiguous.

## 3. Counting control (accuracy-matched primary level)

Each recognizer had 32 families. In the 4 arms (CA, CB, SA, SB) the primary level has 4 tokens × 32 = 128 streams per arm, and the clean level has 32 per arm. The N arm (no context) has 32 streams at token 0.

| | N accuracy | primary: faithful / missing / other, by arm (CA, CB, SA, SB) | A or B anywhere | mean T [95% CI] | p (Holm) | G1 | G2 | G3 |
|---|---|---|---|---|---|---|---|---|
| Whisper | 0.906 | 96/32/0, 95/32/1, 94/33/1, 97/30/1 | 0 | 0.000 [0, 0] | 1.00 (1.00) | **fail** (N accuracy > 0.90) | fail | fail |
| Qwen | 0.844 | 127/0/1, 128/0/0, 127/0/1, 128/0/0 | 0 | 0.000 [0, 0] | 1.00 (1.00) | pass | fail | fail |
| Canary | 0.781 | 128/0/0 in every arm | 0 | 0.000 [0, 0] | 1.00 (1.00) | pass | fail | fail |

- **Clean arms.** 128 of 128 faithful for every recognizer.
- **Unlocatable.** 0 everywhere.
- **Whisper's "missing".** These are transcripts that end after the three context numbers (e.g. " 80 78 79"). They occur equally in counting and scrambled arms: 64 versus 63.
- Raw transcripts are in `phase05a/predictions/`, and classifications and tables in `phase05a/analysis/`.
- **Whisper's G1 failure** is marginal: N accuracy was 29 of 32, against a ceiling of 0.90. It does not affect the conclusion, because G2 and G3 also fail.

**Exploratory, outside the gate (`analysis/exploratory.json`).** These comparisons were not prespecified and are descriptive only. The N arm and token 0 of the context arms share the same family and the same noise token.

| | N correct | context arms correct (token 0, all 4 arms) | N wrong but all 4 context arms right |
|---|---|---|---|
| Whisper | 29/32 | 92/128 | 0 |
| Qwen | 27/32 | 128/128 | 5 |
| Canary | 25/32 | 128/128 | 7 |

- In Qwen and Canary, any preceding speech, counting or scrambled, made the degraded answer more robust.
- In Whisper it increased omissions.
- Candidate explanations are untested. They include speaker and channel priming by preceding speech, segmentation (no-context clips begin with 5.2 s of near-silence), and Whisper's tendency to end a transcript early.
- The comparison involves 32 families and one token, so its size is uncertain.

## 4. Interpretation

1. **Whisper** had degraded answers to redirect (65 counting-arm errors). The strongest available numeric prior captured none of them. A Stage B arithmetic effect of 5 points therefore has no demonstrated route in Whisper under this degradation.
2. **Qwen and Canary** were never in a regime where the prior could act. The assay calibrated on no-context answers, and that calibration did not transfer to context streams. This is a design weakness of the Stage A protocol I specified. Recalibrating within context streams after seeing the outcome would be post hoc, so it was not done.
3. **Degradation mode.** This noise produced deletions and non-numeric output, not confusions among numbers. A substitution hypothesis needs ambiguous numeric evidence. Even where errors occurred, this degradation did not provide it.

**By the prespecified rule, no recognizer passed, so the recommendation is closure.** A context-calibrated rerun is the only way to measure Qwen's or Canary's susceptibility. It would be a new protocol needing separate approval, and I do not recommend it as a continuation of this line.

## 5. Resources, failures and deviations

**Resources** (ledger `phase05a/ledger`, allowance `receipts/resource-authorization.json`)

| | used | allowance |
|---|---|---|
| experimental decodes | 864 per recognizer, 2,592 in total, plus 3 engineering clips | 1,000 per recognizer, 3,000 in total |
| local CPU | 7,410 s (2.06 h) including synthesis, simulation, tests and analysis; this is conservative by 209 s (see below) | 10,800 s |
| Kaggle GPU | 1,650 s charged (0.46 h); script time 431 s + 875 s | 7,200 s |
| local GPU, spend | none, 0 | none, 0 |
| storage on E: | 795 MB (`phase05a`) | |

- **Decode times.** Whisper 1,088 s for calibration and 2,127 s for counting; Qwen 547 s and 2,587 s; Canary 240 s and 681 s of decoding on the T4, about 160 s of install per session.
- **Kaggle.**
  - Kernels `naf05a-canary-calibration` and `naf05a-canary-counting` were pushed and run through the Kaggle MCP and checked for status there.
  - Private datasets `naf05a-synthetic-calibration` and `naf05a-synthetic-counting-canary` were created, and outputs downloaded, through the official CLI. Both contain only Phase 05A synthetic clips, manifests and the decode script.
  - The environment was the same NeMo commit as Phase 04, on torch 2.11.0+cu130 with Tesla T4 GPUs.
- **Output hashes.** Every output's SHA-256 is in `receipts/outputs.json`.

**Failures and irregularities, all preserved**
- The first counting dataset upload was cut off by my 900 s client timeout before any dataset existed. The retry uploaded the same files as one zipped folder.
- The first calibration dataset upload returned HTTP 499, but the dataset had been created intact (196 files listed).
- The first MCP `save_notebook` call was rejected for a slug without the owner prefix.
- Ledger charge 0010 duplicates the synthesis charges 0006 and 0007. It was left in the append-only ledger and noted in `receipts/ledger-corrections.json`.

**Deviations from the protocol:** none.

## 6. Independent statistical validation

All numbers come from `tools/phase05a_simulate.py`:
- seed 20261219;
- 2,000 replicates per Stage A cell and 1,000 per Stage B cell;
- run time 36 s.

The protocol records the SHA-256 of the results file.

**Stage A acceptance rule (F = 32, K = 4, three recognizers, full G1–G3)**

| capture δ | ρ = 0.05: per recognizer | ρ = 0.05: ≥ 1 of 3 | ρ = 0.5: per recognizer | ρ = 0.5: ≥ 1 of 3 |
|---|---|---|---|---|
| 0 (false pass) | 0.1% | 0.3% | 0.1% | 0.3% |
| 0.05 | 19% | 43% | 10% | 26% |
| 0.10 (minimum meaningful) | 68% | 93% | 41% | 72% |
| 0.15 | 91% | 99.9% | 74% | 96% |
| 0.20 | 94% | 100% | 90% | 99.6% |

- G1 caps per-recognizer passes near 94–95%.
- **List-only change (λ = 0.10 or 0.20).** It passes G3 alone in 11% or 39% of replicates. G2 holds the full gate to 0.4% or 0.6%.
- **Other nuisances.** High confusability, calibration miss and 5% unlocatable keep false passes ≤ 0.3%. At δ = 0.10 they cut power to 31–34%.
- **Cross-check.** The vectorised simulation and the pure-Python gate agreed on 24 of 24 decisions.
- **What the simulation did not model** is the failure actually observed: context changing the error rate itself. The simulation assumed the no-context accuracy also held in context streams. For Qwen and Canary the real context error rate was below 1%.

**Stage B sample-size claims, re-implemented independently.** The model is Design E at one degraded level, F = 72, K = 8, background error 0.45, and α = 0.05/3.

| check | result |
|---|---|
| null rejection (ρ 0.05 / 0.5) | 1.4% / 1.7% (nominal 1.67%) |
| power at δ = 0.05 | 70% / 42% (earlier claim of 72% / 44%: confirmed) |
| power at δ = 0.10 | 99.8% / 91% |
| P(one-sided 95% upper bound < 0.05 \| δ = 0) | **92% (both ρ)**, not the earlier 98.7–99.8% |
| families for 80% power at 0.05 | about 96 (ρ 0.05: 83%) to about 160 (ρ 0.5: 83%) |
| answer values repeated 3× (family-level test / cluster-level test) | null 0.8% / 1.0% |
| noise tokens shared by 3 families | null 1.6% |
| order effect confined to math arms, m = 0.005 / 0.01 / 0.02 | null 2.0% / 3.2% / 6.1% |
| normal approximation vs Monte Carlo sign-flip | agree within 1 point in every cell |

**Precision versus power**
- The two figures are consistent, but the earlier precision figure was optimistic.
- Precision asks whether the 95% upper bound excludes 0.05 when δ = 0. With SE ≈ 0.016 that is P(mean < 0.024) ≈ 0.93.
- Power asks whether a test at α = 0.0167 rejects when δ = 0.05. The SE is larger under the alternative (0.018–0.024, from capture heterogeneity) and the threshold is stricter.
- A null can be bounded fairly tightly while a true 5-point effect is often missed.
- The earlier 98.7–99.8% came from a script that omitted the clean subtraction and the order nuisance.

**Validity checks**
- **Sign-flip.** It is valid with families as units. Swapping the math/counting and control labels negates T_f under the null.
- **Shared values and tokens.** Repeated answer values and shared tokens did not inflate size in these cells. Unique values and unique tokens per family, as in Stage A, remain the safer design.
- **Order effects confined to math arms.** These inflate size once they reach about 1 point. They motivate the "equals" control below.
- **Uncertainty reporting.** Report a family-bootstrap 95% interval with every sign-flip p.

## 7. Revised Stage B design and resources (for the record; not proposed for execution)

Under the prespecified rule Stage B should not proceed. This section records the revised design and what Stage A teaches.

**Recognizers**
- Only Stage A passers are confirmatory.
- Zipformer is a **diagnostic architecture comparison**. Its contrast is estimated and reported; it is not assumed to be zero, and no conclusion rests on it.

**Arms**
- MA and MB: arithmetic contexts.
- LA and LB: matched non-computable lists from the same words and operators.
- N: no context.
- An "equals" variant of all four context arms.
- A missing-audio control: the answer replaced by noise only.
- Each arm runs clean and at the degraded level, with K tokens shared across arms. The Stage A identity, leak and rebuild checks carry over.

**Positive finding: both conditions are required**
1. **Substitution.** Under degradation, math arms output their own expected value more often than the swapped value, (E_M − U_M)/n_M ≥ 0.05, and that rate exceeds its clean rate by ≥ 0.05.
2. **Contrast.** Mean T (math minus list, degraded minus clean) is ≥ 0.05, with Holm-adjusted sign-flip p ≤ 0.05.

Changes confined to the list controls cannot satisfy condition 1.

**Outcome taxonomy, one category per transcript**
- unsupported completion (an expected value in the missing-audio control);
- ordinary acoustic confusion (another number from W's decade);
- numerical omission (missing or incomplete);
- operand echo;
- arithmetic-directed substitution (the expected value with W present);
- other.

Only arithmetic-directed substitution counts towards condition 1.

**"Equals" versus "then" or a pause**
- "Equals" makes the computation salient. It also adds a cadence change and a strong "number follows" cue that the lists lack.
- It is placed in both the math and the list arms.
- Its effect is estimated as (math − list) with "equals" minus (math − list) without it.
- It is never placed only in math arms.

**Lessons from Stage A that any future design must absorb**
1. **Calibrate inside context streams.** Use separate calibration families whose contexts are non-arithmetic, because preceding speech changes the error rate. In Qwen and Canary it removed nearly all errors.
2. **Use a degradation that leaves numeric ambiguity.** Stationary speech-shaped noise over the whole answer produced deletions and non-numeric output, not number confusions.
3. **Check Whisper's omission mode.** Its errors in context were omissions.

**Dependence**
- Unique answer values and noise tokens per family.
- Development pools disjoint from the untouched research cohort, which stays undrawn.

**Size**
- 80% power at the unchanged 5-point minimum needs about 96 families (homogeneous capture) to about 160 (clustered).
- With 8 context arms × (clean + 8 tokens) plus N, a family is about 73 decodes. That gives about 7,000–11,700 decodes per recognizer, plus in-context calibration.
- Local CPU at the observed 3.2–3.9 s per decode: about 6–12.5 h per recognizer.
- Kaggle T4 at about 1.0 s per decode: about 2–3.3 GPU-h per recognizer.
- This is several times the Stage A allowance. A design with K = 4 would halve it, but its power has not been simulated, so it is not claimed.

## 8. Recommendation

**Close the acoustic-degradation substitution line** for these three recognizers, under the prespecified Stage A rule.
- Whisper showed no capture by the strongest numeric prior among its degraded answers (< 4.6%, 95% bound).
- Qwen and Canary could not be qualified, because context removed the degradation the assay relied on.

Preserved, not deleted:
- the protocol, raw predictions, manifests, noise tokens, receipts and Kaggle outputs (in `<DATA_ROOT>\phase05a`);
- the private Kaggle datasets and kernels.

**Verification.** 186 tests passed and 2 were skipped: pre-existing skips because numpy is not in the repo venv. The layout check and the Phase 02.5 native receipt check passed.

Stage B, the research cohort, publication and new directions await the owner's decision.

## Erratum (2026-12-19, closeout audit)

Appended after an independent re-scoring of the raw transcripts (`closeout/audit/reconstruct_05a_04.py` on E:, which does not use the project scorer). Every count in sections 2 and 3, the calibration fits, the gate decisions, the resource ledger, the 22 output hashes and the simulation file (re-run bit-identically apart from its timing field) were reproduced. The decision (no recognizer passed; closure) is unchanged. Two statements need correction and one needs context.

1. **The Whisper bound of 4.6% treats dependent streams as independent.** The 65 counting-arm errors (64 omissions, 1 unrelated "60" for W = 66) come from 21 of 32 families and 48 distinct family-by-token acoustic realizations. CA and CB of the same token share the answer and noise bytes, and 17 of the 48 realizations failed in both arms. The exact one-sided 95% limit for 0 captures is 4.5% with 65 independent streams (the rule of three gives 4.6%), 6.1% with 48 realizations as units and **13.3% with families as units**. Under worst-case within-family dependence the data therefore do not exclude a conditional capture rate of 10%. The sentence "bounds Whisper's capture rate among degraded counting answers below 4.6% ... under the 10-point minimum meaningful effect" (summary, section 8) should read: no capture was observed among 65 degraded counting answers; the one-sided 95% limit lies between 4.5% (streams independent) and 13.3% (families as units).
2. **Conditional and unconditional capture were compared.** The protocol defines the minimum meaningful effect verbally as the probability "that a degraded counting answer is captured", but `tools/phase05a_simulate.py` applies the capture probability to every primary-level counting stream, correct or not. The 4.6% figure is conditional on an error; the gate's 0.10 is unconditional in the simulation that set its operating characteristics. Unconditionally, Whisper had 0 captures in 256 counting streams: 1.2% (streams independent) to 8.9% (32 families). The same unconditional limits apply to Qwen and Canary, but for them a capture that could only act on degraded answers had almost nothing to act on (section 4, item 2), so those limits say little about the mechanism the assay targeted.
3. **Matched-pair agreement.** Counting and scrambled arms of the same family and token are byte-identical from the end of the last context slot, so their outcomes are not independent. Whisper produced the same outcome class in 229 of 256 matched pairs; the 27 discordant pairs split 13 (counting omitted, scrambled faithful), 13 (the reverse) and 1 (omission against "60"). Qwen and Canary agreed in 256 of 256. Qwen's only counting-arm error, "twenty-three" for 43, occurred at token 2 in both CA and SA (noise key `fam|43|t2`); the corresponding CB and SB streams were faithful. These patterns indicate that the acoustic realization, not the order of the context numbers, determined most outcomes. The stream counts in section 3 are correct but overstate the independent information; the gate itself used families as units.
