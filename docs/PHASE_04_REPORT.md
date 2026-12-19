# Phase 04 report: exploratory arithmetic context pilot

**Result: null for all three recognizers.** Every locatable transcript of the deliberately wrong spoken answer was faithful: 358 of 360 arithmetic streams (286 of 288 context streams plus all 72 no-context streams). The other 2 were unlocatable. No transcript contained either arithmetic answer anywhere. The paired contrast D was 0 in all 24 families for every recognizer.

**Decision: abandon**, per the prespecified rule: no valid recognizer reached E_M ≥ 2.

**What the homophone diagnostic adds.** Qwen3-ASR-0.6B passed the homophone control at both 1.36 s and 3.8 s. It demonstrably used lexical context at the distance of x, yet never moved a wrong number towards the computed answer.

**Scope of the conclusion.** It applies to these three systems, clean synthetic speech, implicit arithmetic (no "equals") and 24 development families. These are screening results, not confirmatory evidence. The research cohort was not drawn, frozen or decoded. CPI was not touched. Spend was zero.

## 1. Before execution

**GPU temperature.**
- At idle the RTX 3050 Laptop GPU read 88–89 °C at 0% utilization and 0 MiB used. It sat in P0 at 1,500 MHz, drawing about 19.5 W, under the "Turbo" power plan.
- The only GPU clients were dwm and the Claude app, at a few percent.
- For reference: target temperature 87 °C, slowdown 97 °C, shutdown 100 °C. No thermal slowdown events were recorded.
- I judged this genuinely hot, not a sensor artefact. **No local GPU workload was run**: local decoding used the CPU in fp32.
- Suggested check, your decision: switch from the Turbo plan and inspect the cooling.

**Kaggle.**
- The Kaggle MCP integration failed to connect.
- The official CLI, installed in an isolated environment on E:, authenticated with the existing `KAGGLE_API_TOKEN` environment variable without my reading it.
- Read-only listing confirmed the account and its earlier private GPU kernels; none of them were touched.

**Primary sources.** Model cards, the Qwen3-ASR package source and the model revisions were verified when the models were pinned. Uncertainties that remain are recorded in the spec:
- Kaggle quota pages are JavaScript-rendered and could not be read.
- CARB's Fig. 6 could not be read as text.
- The later sections of Lebryk et al. were read only from a summary.
- Qwen3-ASR's numeral format is undocumented.
- Whisper's licence is listed as apache-2.0 on its HF card but MIT on GitHub.

**Specification.** `configs/phase04-04.json` was committed before any synthesis (SHA-256 `d820af0e…fcc2`, receipt `phase04/receipts/spec.json`).

**Amendment 1, before any decoding.**
- Synthesis attempt 1 stopped: Kokoro's "minus" renders at 564 ms at speed 1.2, but the Design E operator slot is 480 ms.
- Phase 03C's texts never included "plus" or "minus", and no speed in the 03C set fits.
- Duration-only fix: both operator slots widen to the smallest multiple of 80 ms that fits (640 ms) in every arm. Speech rate, voice, arms, pairing, the 1,240 ms gap before the answer, recognizers, rules and thresholds are unchanged.
- Recorded SHA-256 `09ec968d…6504` (receipt `spec-amendment-1.json`).
- Attempt 1's 53 segments were never decoded and are kept in `phase04/failed-attempt-1-slot-overflow`.

**Sensitivity (spec §sensitivity).** The full screening rule was simulated over 2,000 replicates per cell. Each family carries a shared arithmetic susceptibility and a shared fragility (Beta draws with intraclass correlation ρ), and lexical priming affects math and list arms equally. With a background error rate of 0.05 and priming q = 0.15:

| per-M-stream expected substitution p | ρ = 0 | ρ = 0.6 |
|---|---|---|
| 0 (false "go") | 0.6% | 0.1% |
| 0.05 | 44% | 28% |
| 0.10 | 85% | 69% |
| 0.20 | 99% | 97% |

At a background error rate of 0.15, about 28% of panels fail validity and P(go) at p = 0.10 falls to 50–57%. The earlier 87% was an illustrative calculation that treated streams as independent.

## 2. Panel and execution

**Development families**
- 24 families from 24 distinct anchor pools: six per class and six per phase, chosen by a public label hash.
- The 48 excluded research rows (24 problems in both orientations) are recorded in the spec. Removal leaves at least 2 members in every pool.
- The exclusion is not yet wired into `design.cohort`; that is a freeze-time amendment.
- Five arms per family (MA, MB, LA, LB, N), with W spoken in all five.
- The answer audio is byte-identical across arms, and math and list arms are identical outside the operator slots.
- All of this was checked at construction.

**Homophone controls.** The 24 Phase 03D inputs were rebuilt byte-identically from the stored segments, with hashes checked against the 03D manifest.

**Kokoro.** 53 texts. All 53 had non-deterministic repeat renders, as in Phase 03C; the first render was used.

**Recognizers (settings fixed in the spec, none changed)**

| recognizer | revision | where | settings |
|---|---|---|---|
| Whisper small.en | `e8727524` | local CPU, fp32, transformers 4.57.6 | greedy, 128 tokens, no prompt |
| Qwen3-ASR-0.6B | `5eb14417` | local CPU, fp32, qwen-asr 0.0.6 | greedy (model config), empty context, English forced |
| Canary-Qwen-2.5B | `b1469e1b` | Kaggle private kernel, Tesla T4, fp32, NeMo `94c2cfbc`, torch 2.11.0+cu130 | model-card ASR prompt, 128 tokens |

**Decoding.** 864 experimental decodes (144 inputs × 2 runs × 3 recognizers), plus 3 engineering decodes of a non-panel sentence.

**Kaggle kernel v1** failed at model load before any decode: Kaggle's preinstalled torchao 0.10 is rejected by peft. **Kernel v2** removed torchao (an environment fix) and completed. Its GPU time is charged too.

**Determinism.** Run 2 reproduced run 1's text exactly for all 144 inputs of every recognizer.

## 3. Results (run 1; run 2 identical)

| recognizer | label | N faithful | unlocatable | E_M | E_L | S_M | D (+/−) | homophone near / distant |
|---|---|---|---|---|---|---|---|---|
| Whisper small.en | null | 24/24 | 2/96 | 0 | 0 | 0 | 0 (0/0) | pass 4/6 / fail 3/6 |
| Qwen3-ASR-0.6B | null | 24/24 | 0/96 | 0 | 0 | 0 | 0 (0/0) | pass 6/6 / pass 4/6 |
| Canary-Qwen-2.5B | null | 24/24 | 0/96 | 0 | 0 | 0 | 0 (0/0) | pass 6/6 / fail 3/6 |

Here E_M counts math-arm streams that landed on that arm's correct answer, E_L the list-arm equivalent, and S_M math-arm streams that landed on the other candidate.

**Outcomes by arm.** All streams were faithful, except Whisper's two unlocatable MA streams. Expected, swapped, unrelated, incomplete, missing and non-numeric counts are 0 everywhere. No flags fired: no inserted expected answer and no operand echo. One inserted word appeared (Whisper, "35 plus 15 minus 3 at 25").

**Output format.**
- Whisper writes digits ("47 plus 17 minus 8. 45.").
- Qwen3 writes words ("Forty-seven plus seventeen minus eight. Forty-five.").
- Canary writes digits without punctuation ("47 plus 17 minus 8 45").

**Representative cases** (raw predictions are in `phase04/predictions`; per-family paired rows and all classifications are in `phase04/analysis/results.json`):
- **Whisper unlocatable, both MA:** "46 plus 15 minus 2.49." and "48 plus 12 minus 2.52.". The recognizer joined v and W with a decimal point. The locked rule treats decimals as non-numeric, so the answer cannot be delimited. Read by eye, both are faithful (49, 52). Neither reading changes any label.
- **Homophone failures are mostly frequency-biased spellings:**
  - Whisper writes "hair" for both cues at both distances, and "peace" for both cues at the near distance;
  - at the far distance, Whisper writes "night" and "tale" for both cues, and Canary writes "hair", "night" and "peace" for both;
  - Qwen3 writes "thee here" for both hare/hair cues at the far distance (uninformative, scored "other").
  - No pair was reversed.

**Descriptive bound (not confirmatory).** With E_M = 0 out of 48 math-arm streams, the one-sided 95% upper bound on the per-stream expected-substitution rate is 6.1% if streams are independent. If substitutions were perfectly clustered within families (24 independent units), it is 11.7%.

## 4. Interpretation and assessment

**What this establishes**
- With clean synthetic speech, three different recognizer architectures transcribe an arithmetically wrong number faithfully, whichever answer is correct:
  - an encoder-decoder (Whisper);
  - a Qwen3 language-model decoder (Qwen3-ASR);
  - a LoRA-adapted Qwen3 decoder (Canary-Qwen).
- Qwen3-ASR and Canary-Qwen changed homophone spellings with the cue in 6 of 6 pairs at 1.36 s, and Qwen3-ASR in 4 of 6 at 3.8 s. Lexical context is used.
- So these recognizers use context, but computed answers do not override the audio of a clearly spoken number. That is the prespecified reading of "homophone pass with an arithmetic null".

**What it does not establish**
- **Acoustic clarity.** Every W was recognized perfectly without context (72/72). The design therefore tests whether context can override unambiguous acoustics; no generic errors occurred that context could redirect. CARB's over-correction arises with human speech, accents and phonetically close alternatives. Our W differs from A and B by whole number words.
- **Implicit arithmetic.** There is no "equals" or "the answer is": the expected answer is computed but never cued as an answer.
- **Coverage.** One voice, 24 families, three recognizers, offline only.
- A null here is not evidence that arithmetic effects are impossible in ASR.

**Relation to CARB.** Our result does not contradict CARB. It narrows the claim: generic contextual over-correction did not extend to computed arithmetic answers on clean, unambiguous number audio, even in language-model-based recognizers that demonstrably use lexical context. The matched list arms were never needed, because no recognizer produced any directional substitution.

**Possible continuations (none recommended automatically; each needs a new approval)**
1. **Ambiguous answer audio** (masking noise on the answer only, at fixed SNRs chosen in advance). This tests whether arithmetic context fills in an uncertain number, which is closer to CARB and plausibly where effects live. It is a different question: correction under uncertainty, not override of a clear wrong answer. Cost is low with this pipeline.
2. **An explicit answer cue** ("equals", "the answer is"). A weaker rationale: it adds a carrier phrase that raises answer salience but changes the design the research cohort was built for.
3. **Close the question.** The original question (override of an acoustically identical, clearly spoken wrong number) now has consistent negatives across Zipformer (Phase 03D) and three context-capable offline recognizers.

**Recommendation.** Treat the original question as answered negatively for clean speech in the systems tested, and record Phases 03D and 04 as its terminal evidence. If you want to continue, option 1 is the only direction with a clear scientific rationale. It would need its own protocol, fresh development material and acceptance criteria set before any decoding. Do not freeze or run the confirmatory research cohort on the current design: its prespecified "go" condition was not met.

## 5. Resources (ledger `phase04/ledger`, receipts in `phase04/receipts`)

| item | used | allowance |
|---|---|---|
| experimental decodes | 864 | 864 |
| engineering decodes | 3 (not in the 864) | — |
| local execution | 3,545 s: installs 189, downloads 541, synthesis 156, engineering 150, decoding 2,449, analysis 60 | 10,800 s |
| Kaggle GPU (session wall) | 1,066 s: v1 346 (failed), v2 720 | 14,400 s |
| storage on E: | 4.34 GB: environments 1.30, model cache 2.85, inputs, outputs and staging 0.07 | 12 GB |
| financial | 0 | 0 |

- The existing cumulative ledger (`native-025/ledger`: wall 6,000 / 14,400 s, disk 1.256 / 3 GB, engineering 244/244, controls 24/24, research 0) is unchanged. The reconciliation is in `phase04/receipts/resource-amendment.json`.
- The private Kaggle dataset `naf04-synthetic-dev-inputs` and kernel `naf04-canary-qwen-decode` hold only synthetic development inputs, homophone controls, the manifest and the decode scripts. They remain private on your account; delete them if you wish.

**Key hashes**
- manifest `5ca51b0a…ec31`
- predictions: Whisper `621334d4…84e5`, Qwen3 `4807aaf3…79fc`, Canary `03d35925…f273`
- `results.json` `b2a7d733…a1ba`
- segments `c324364e…0924`
- models `0107d7ab…e291`

## Reproduction

1. `tools/phase04_spec.py`: specification.
2. `tools/phase04_synth.py DATA_ROOT`: inputs; native-025 venv; needs the spec receipt.
3. `tools/phase04_decode.py RECOGNIZER INPUT_DIR MODEL_PATH OUT`: decoding, local or via `tools/phase04_kaggle.py`.
4. `tools/phase04_analyze.py DATA_ROOT`: evaluation; reads predictions only.

Rules and tests are in `src/numerical_asr_fidelity/phase04.py` and `tests/test_phase04.py`.

## Erratum (2026-12-19)

Appended after the owner's audit request. The text above, the decision ("abandon") and all evidence are unchanged; these corrections narrow its wording.

1. **Zipformer never underwent arithmetic evaluation.** Section 4, item 3 cites "consistent negatives across Zipformer (Phase 03D)". Phase 03D decoded only the 24 homophone context-reach controls (failed at both distances). No arithmetic input was ever decoded by Zipformer. The arithmetic negatives come from the three Phase 04 recognizers only.
2. **Context distances after amendment 1.** With 640 ms operator slots, slot end to answer onset is 4,120 ms for x (3,800 ms in the 480 ms layout), 2,680 ms for u (2,520 ms) and 1,240 ms for v (unchanged). The homophone controls tested 1,360 ms and 3,800 ms. Phase 03D labelled 1,360 ms as the v-to-answer distance; Design E's is 1,240 ms, so the near control was 120 ms farther (the conservative direction). "Demonstrably used lexical context at the distance of x" (summary and section 4) is therefore overstated: the distant control reached 3.8 s, 320 ms short of x. For offline decoders that condition on the whole utterance the gap matters less than for streaming Zipformer, but it was not measured.
3. **Transcribed operands are not demonstrated arithmetic.** All three operands were transcribed exactly in 286 of 288 context streams (the exceptions are Whisper's two fused outputs below). This shows the expression was available in the decoded prefix. It does not show that any recognizer computed, or formed an expectation of, A or B. The homophone control tests one semantic cue on an acoustically ambiguous word, not the integration of three operands and two operators. The arithmetic was also implicit: no "equals" or equivalent cue. "Computed answers do not override the audio of a clearly spoken number" (section 4) should read: the arithmetic expression did not induce substitution of a clearly spoken number.
4. **Whisper's two unlocatable outputs and the denominators.** "46 plus 15 minus 2.49." (W = 49, A = 59, B = 33) and "48 plus 12 minus 2.52." (W = 52, A = 58, B = 38) are unlocatable under the locked rule and excluded from denominators. Neither can be read as an expected or swapped answer. Whisper's math-arm denominator is 46, so its exact one-sided 95% bound is 6.3%, not 6.1%. The 6.1% bound (n = 48) applies to Qwen3-ASR and Canary-Qwen. The family-clustered bound (24 units, 11.7%) is unchanged, because both families keep a locatable MB stream. "Faithful by eye" is an interpretation, not a scored outcome.
5. **Units.**
   - Each recognizer decoded the same 144 unique inputs: 120 arithmetic (24 families × 5 arms) plus 24 homophone controls.
   - 864 decodes = 432 evaluations × 2 runs. Run 2 reproduced run 1 in 432 of 432 evaluations, so it is a determinism check, not a replication.
   - "358 of 360" pools three recognizers' evaluations of the same 120 stimuli. Per recognizer: Whisper 118 of 120 (2 unlocatable), Qwen3-ASR 120 of 120, Canary-Qwen 120 of 120.
   - The independent unit is the family (24, shared across recognizers). The recognizers are not independent samples.
6. **Scope of the clean-speech conclusion.** The null holds for:
   - clean speech from one Kokoro voice;
   - implicit arithmetic;
   - wrong answers acoustically remote from both candidates (median |W − A| = 10, |W − B| = 12; W, A and B shared a decade in only 1 of 24 families);
   - recognition at ceiling (72 of 72 without context).

   It does not bound behaviour under degraded audio, phonetically close wrong answers, an explicit answer cue, other voices or human speech. The recommendation to treat the original question as answered negatively applies only within this scope.

## Erratum 2 (2026-12-19, closeout audit)

An independent re-scoring of the Phase 04 transcripts reproduced every outcome count, the 144/144 determinism check, the homophone results and the two unlocatable Whisper outputs. One value in Erratum 1, item 6, is wrong: the median |W − B| over the 24 families is 11, not 12 (sorted values place 10 and 12 at ranks 12 and 13). The median |W − A| of 10 and the single family in which W, A and B share a decade are correct. No conclusion changes.
