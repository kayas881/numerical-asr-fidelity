# Phase 03C report: controlled speech-source redesign

**Recommendation: B.** The prespecified rule applied to the 192 matched engineering streams selects B: terminate the current recognizer and speech configuration, because measurement at the preserved T+640 ms endpoint remains infeasible.

**Main finding.** Replacing eSpeak with Kokoro-82M was a large improvement. Faithful recognition at T+1280 rose from 37/80 to 77/80 on identical intended items:
- 41 items were correct with Kokoro only, and 1 with eSpeak only (exact McNemar p = 2×10⁻¹¹).
- Preceding speech did not degrade Kokoro answers.
- The speech source, not contextual interference, was the principal cause of the Phase 03B failure.

**Why Kokoro still fails Design E at T+640.** Some answer values are committed by the recognizer later than 640 ms after the answer ends. One value ("twenty seven") was unresolved at T+640 in all four conditions. Every family drawing such a W value would lose all four context slots at once. At the observed rates, the simulated chance of a valid decision is about 0%.

**What I did not do.** No protocol freeze, seed draw, research family selection, homophone decoding or research run. No training, no human data, nothing published, no CPI change, zero spend.

## 1. Speech-model selection and rationale

**Process.** The selection rule and the assessment of candidates were committed in `f6f751f` (`configs/speechsource-selection-03c.json`) before the download and before any synthesis.
- Hard constraints: rights, runtime, non-autoregressive synthesis, no watermark, readable English pronunciation, maintained project.
- Tie-break: a pronunciation frontend independent of espeak-ng, then the larger stated training set.

| candidate | outcome | primary-source reason |
|---|---|---|
| **Kokoro-82M v1.0** | **selected** | See the next table. |
| Matcha (icefall, LJSpeech) | passes, lost tie-break | Uses espeak-ng phonemes; one 24 h speaker. |
| Piper, ljspeech voice | excluded | Phonemes come from espeak-ng. `rhasspy/piper` was archived on 2025-10-06; its successor is GPL-3.0. |
| Piper, lessac voice | excluded | Blizzard 2013 dataset licence not verified. |
| Piper, libritts_r voice | excluded | Its model card says "Fine-tuned from English lessac medium", so it inherits the lessac licence. |
| StyleTTS2 | excluded | Pre-trained models require informing listeners that "speech samples are synthesized". |
| F5-TTS | excluded | cc-by-nc-4.0. |
| XTTS-v2 | excluded | Coqui Public Model License. |
| Chatterbox | excluded | Perth watermark on every output; retired. |
| KittenTTS 2 | excluded | Model licence is a separate community licence I could not verify. |

**Kokoro facts, verified against primary sources.**

| fact | source |
|---|---|
| Apache-2.0 weights; 82 M parameters | huggingface.co/hexgrad/Kokoro-82M |
| StyleTTS 2 + ISTFTNet, decoder only, no diffusion | same model card |
| Trained on "permissive/non-copyrighted audio data": public-domain audio, Apache/MIT-licensed audio, and synthetic audio from closed TTS providers (no open-model or voice-clone audio) | same model card |
| No restriction or disclosure terms on generated audio | same model card |
| af_heart is the only American English voice with overall grade A | VOICES.md |
| sherpa-onnx package `kokoro-multi-lang-v1_0`: 24 kHz output, readable `lexicon-us-en.txt`; Apache-2.0 LICENSE in the archive | sherpa-onnx docs and archive |
| Speaker 3 = af_heart | read from the model's own metadata |

**Provenance caveat.** The synthetic part of Kokoro's training data comes from closed providers whose terms are not stated. Before any public redistribution of generated research audio, someone should check that the Apache-2.0 grant is sufficient; I am not in a position to resolve that.

**Acquisition.**

| item | value |
|---|---|
| archive | 333.7 MB, SHA-256 `60703707…f7a4` |
| location | `<DATA_ROOT>\tts-03c` |
| total on disk | 751 MB, against the separate 3 GB allowance |
| receipt | `tts-03c\receipts\acquisition.json`, with every extracted file hashed |
| new Python dependencies | none; the pinned sherpa-onnx 1.13.3 already supports Kokoro |
| execution | CPU only; GPU not used |

## 2. Prespecified comparison protocol

**Specification.** `configs/speechsource-03c.json`, SHA-256 `8bfd5ae9…03dc2`.
- Committed in `f4949ca`. Receipt `receipts/speechsource-spec.json` was recorded at 10:28:22Z, before any Kokoro synthesis or Phase 03C decoding.
- Materials come from `speechsource.py`. The stage refuses to run if the spec or the stream plan changes.

**Materials.**
- **Answers:** 20 compound values in the research answer domain (21–89, not multiples of ten), chosen by hash rank round-robin over decades. Repdigits are excluded because the unit word would equal the prefix-neighbour operand.
- **Conditions per answer**, all sharing one phase and, within each source, byte-identical answer PCM:
  - **S:** no context.
  - **L:** non-numeric list ("maple then cedar then willow").
  - **P:** "*first* then *u* then *v*", with v the prefix neighbour of the tens word ("six" before "sixty …").
  - **F:** the same list with an unrelated v.
- **Negatives:** 16 matched silent-answer streams per source.
- **Disjointness:** no arithmetic, no plus/minus. First items are excluded anchors or tens. Every context numeral is unrelated to the answer, so misattribution can be identified.
- **Phases:** all four, five answers each.

**Layout and Kokoro-specific rules.**
- Protocol v2 timing layout, unchanged recognizer.
- Kokoro rules replaced the eSpeak ones: 24 kHz float output, edge test at −30 dBFS, resampling 2/3, the common guard, and full lexicon coverage (no espeak-ng fallback).
- Speed: the slowest prespecified speed at which every segment fits its slot.

**Blocks.**
- Block 1: condition S, both sources, 48 streams.
- Block 2: the remaining 144 streams.
- Early stop after block 1 if the Kokoro no-context score was 16/20 or lower, or any S negative gave a false numeric extraction. It did not trigger.

**Criteria, set from the prospective simulation** (`tools/design_power_v3.py`, output `design-power-03c-prospective.json`, SHA-256 `c95288ac…6692`).

Variables used below: r = independent per-slot unresolved rate; h = share of families lost entirely because their W answer value is "hard"; f = no-context (N arm) fidelity.

- **Viability boundary.** Design E reaches a valid, correct decision with probability ≥ 0.8 under both D = 0 and μ = 0.20 only when:
  - r ≤ 2% with no correlated loss (h = 0), or
  - r ≤ 0.5% with h ≤ 0.5%.
- **f matters less.** Between 0.90 and 0.98 it changes little once the 80% validity floor is met. Correlated, answer-level loss is the binding variable.
- **Proceed (A)** required all of:
  - no false extraction;
  - no misattribution;
  - ≥ 90% attributable;
  - context unresolved at T+640 ≤ 2/60;
  - no hard answer;
  - no-context faithful ≥ 19/20.
- **Gross failure:** context unresolved ≥ 5/60, ≥ 2 hard answers, or no-context faithful ≤ 16/20.
- **Recognizer investigation (C):** required context-specific failures in both sources.

## 3. Paired engineering outcomes

**Run.**

| item | value |
|---|---|
| run id | `speechsource-1797589718503043000` |
| elapsed | 529 s |
| peak working set | 751 MB |
| streams / audio | 192 streams, 1,365.8 s (cap 1,536 s) |
| Kokoro speed | 1.2. "then" is 552 ms at speed 1.0 and 484 ms at 1.1, longer than its 480 ms slot. |
| output hashes | `speechsource.json` `ab15bb49…58f9`; `manifest.json` `18684a7b…af4e`; `segments.json` `19b0db73…5327` |
| raw packet logs | kept for all 192 streams |

**Faithful / resolved, by condition and horizon (n = 20 per cell).**

| horizon | eSpeak S | eSpeak L | eSpeak P | eSpeak F | Kokoro S | Kokoro L | Kokoro P | Kokoro F |
|---|---|---|---|---|---|---|---|---|
| T+320 faithful | 1 | 2 | 1 | 2 | 6 | 5 | 7 | 6 |
| T+640 faithful | 5 | 12 | 9 | 10 | 18 | 19 | 18 | 18 |
| T+640 resolved | 6 | 12 | 9 | 10 | 18 | 19 | 18 | 18 |
| T+1280 faithful | 6 | 12 | 9 | 10 | 18 | **20** | 19 | **20** |
| attributable, T+640 | 18 | 20 | 15 | 19 | 20 | 20 | 19 | 20 |

**Other quantities.**
- **Incorrect but attributable:** only at T+320, as truncated compounds such as "twenty" for "twenty seven" (eSpeak 28, Kokoro 37). None at T+640 or T+1280 in either source.
- **Delayed preceding operand** (context numeral in the slot): 0 in both sources.
- **False extraction in silent negatives:** 0 of 64 horizon checks in both sources. Every negative was empty.
- **Revisions after onset:** 0 streams in both sources.
- **Inserted number words:** Kokoro 0. eSpeak inserted words in 7 streams, including "eighteen fifty one" and "sixteen months", 4 of them with no context.
- **Commitment of the final value, measured from answer end:**
  - Kokoro: median 420–460 ms per condition, range 200–820 ms.
  - eSpeak: median 470–530 ms.

**Paired items (faithful at T+1280, n = 80).**

| outcome | items |
|---|---|
| both correct | 36 |
| Kokoro only | 41 |
| eSpeak only | 1 |
| neither | 2 |

**Context versus no context.**
- Kokoro: 1 answer failed only in context and 2 failed only without context (sign test p = 0.88).
- eSpeak: 3 and 3.
- Errors are not concentrated after preceding speech in either source. Kokoro context conditions scored 59/60 at T+1280, against 18/20 with no context.

**Prespecified decision** (`speechsource.decide`): **B**.

| criterion | Kokoro result | needed to proceed | verdict |
|---|---|---|---|
| context unresolved at T+640 | 5/60 | ≤ 2/60 | gross failure (≥ 5) |
| no-context faithful at T+1280 | 18/20 | ≥ 19/20 | below proceed |
| hard answers (T+1280) | 0 | 0 | passes |
| misattribution | 0 | 0 | passes |
| attributable | 79/80 | ≥ 72 | passes |

C was not met, because failures were not context-specific.

## 4. Failure analysis (all Kokoro failures)

| stream | T+640 slot | outcome | cause |
|---|---|---|---|
| L-27, P-27, F-27 | "twenty seve" | correct at T+1280, committed at +700 ms | Late commitment. "seven" is finalized after T+640. |
| F-89 | "eighty ni" | correct at T+1280, committed at +820 ms | Late commitment. |
| S-27 | "chapter twenty seven" | unresolved at every horizon | "CHAPTER" inserted 480 ms after onset. |
| S-89 | "about eighty nine" | unresolved at every horizon | Inserted "about". |
| P-65 | (none) | unattributable | Context "…then six" was emitted as "SIX" before onset. The answer was then appended as "TY FIVE" without a word boundary, after 1.24 s of silence. |

**Late commitment is correlated by answer value.**
- At T+640, "twenty seven" failed in 4 of 4 conditions and "eighty nine" in 2 of 4. With fixed cached audio, every research family whose W is such a value loses all four context slots at once. This is exactly the correlated loss h that the simulation identifies as fatal.
- The cause is the recognizer's chunk and lookahead latency set against T+640, not misrecognition: 59/60 context slots were correct by T+1280.

**No-context insertions.** "Chapter" and "about" before an isolated number fit the recognizer's audiobook training domain. They appear only without preceding speech. The research N arm is a no-context condition, so the same risk applies there.

**Fusion across silence.** The prefix-neighbour hazard (v = "six", W = "sixty …") exists in the real arithmetic layout. The timing method detected it rather than misattributing it: there were no misattributed values.

**eSpeak.**
- No-context faithful 6/20. Phase 03B's 3/3 in silence was a small-sample overestimate.
- Seven answers failed in all four conditions; transcripts include "follow thee to", "the aby three" and "wendy emin".
- These numbers come from eSpeak's synthesis itself, not from context.

**Kokoro determinism.**
- None of the 51 texts rendered byte-identically twice. Maximum absolute difference was 0.094, and 34 of 51 differed in length.
- The pinned ONNX graph is stochastic, so generated audio is reproducible only from the stored PCM (canonical first render, hashed, kept in the run folder), not from model plus text.
- Byte-identical reuse within the study is unaffected, because each segment is rendered once and cached.

## 5. Targets and statistical readiness

| level | what it means here |
|---|---|
| Observed rates | Kokoro, T+640: context unresolved 5/60 (8.3%); no-context faithful 18/20; correlated late answers 1–2 of 20. |
| Statistical uncertainty | 5/60 gives a one-sided 97.5% interval of 2.8–18%. 18/20 gives 68–99%. The 98% resolution target is excluded at T+640. |
| Screening out gross failure | Met for eSpeak (gross on every axis) and for Kokoro at T+640 (context ≥ 5/60). |
| Justifying a larger qualification sample | Would have required the proceed tier; not met. |
| Freezing | Not reachable in any engineering sample. It would need at least 369 context slots with zero losses (r < 1%) plus exhaustive testing of all 63 possible W values. A perfect 60/60 still allows r up to 6%. |

**Assessment of the two targets.**
- **98% resolution** is necessary but not sufficient: correlated loss above about 0.5% defeats Design E even at 99% per-slot resolution.
- **95% no-context fidelity** is stricter than power requires (0.90 suffices once the validity floor is met). It remains reasonable for interpretability.
- The original +0.10 threshold and T+640 endpoint are unchanged.

## 6. Updated simulation (Design E, λ = 0.9, 2,000 replicates)

`design-power-03c-observed.json`, SHA-256 `40b67e39…a7158`. Columns are the probability of a valid, correct decision.

| scenario | r | h | f | D = 0: excludes +0.10 | μ = 0.20: replicates |
|---|---|---|---|---|---|
| Kokoro T+640, point estimate | 0.035 | 0.05 | 0.90 | 0.00 | 0.00 |
| Kokoro T+640, all loss independent | 0.083 | 0 | 0.90 | 0.00 | 0.02 |
| Kokoro T+640, optimistic | 0.01 | 0.02 | 0.95 | 0.10 | 0.61 |
| Kokoro T+1280 (hypothetical endpoint) | 0.017 | 0 | 0.90 | 0.98 | 1.00 |
| eSpeak T+640 | 0.30 | 0.35 | 0.30 | 0 (invalid) | 0 (invalid) |

The T+1280 row only shows where the obstacle lies. It is not a proposal: the endpoint is preserved, and choosing it after seeing these commitment times would be outcome-informed.

## 7. Resources

| item | value |
|---|---|
| engineering | 244/244 streams; 27,733,440 / 30,457,280 samples |
| wall ledger | 5,400 / 14,400 s (Phase 03C stage cap 1,200 s; 529 s used) |
| study disk ledger | 1.226 / 3 GB (stage actual 12 MB) |
| TTS allowance | 751 MB / 3 GB |
| memory peak | 751 MB / 6 GB |
| Design E with Kokoro, if it were ever run | ≈ 11,330 s audio (mean padded answer 721 ms); ≈ 940 s decoding. It would fit the remaining 9,000 s of wall time and 1.77 GB of disk; segment PCM must be stored (about 4 MB). |

## 8. Verdict

**Recommendation B**, as computed by the prespecified rule.
- With Kokoro, the pinned Zipformer recognizes these compound numerals well (77/80) and attributes them cleanly. It does not commit them reliably within 640 ms of the answer's end.
- The failures concentrate on particular answer values. At the preserved T+640 endpoint, Design E would almost certainly be uninformative.
- **C is not supported:** there is no evidence of recognizer context interference.
- **Ruled out:** this configuration with the current endpoint.
- **Not ruled out:** whether the scientific question is answerable under a different endpoint or answer construction. That would be a new owner decision, needing fresh validation material, because the latencies seen here would otherwise inform it. I have not started any such redesign.

## 9. Limitations

- 20 answers out of the 63 possible W values. Which values are late is estimated, not exhausted.
- One synthetic voice at speed 1.2, which was forced by the length of "then". Natural-rate speech was not tested.
- Engineering material uses "then" lists, not the arithmetic layout.
- Kokoro audio is not reproducible from the model alone.
- Rights in the synthetic part of Kokoro's training data are unverified.

## Reproduction

```powershell
rtk proxy uv run --locked --offline pytest -q
```
```powershell
rtk proxy <DATA_ROOT>\native-025\venv\Scripts\python.exe -I -B tools/design_power_v3.py OUT.json <DATA_ROOT>\native-025\observed-03c.json
```
Stage: `tools/qualify.py DATA_ROOT speechsource`. It needs the hashed spec receipt and refuses to repeat.

## Erratum (added 2026-12-18 after the Phase 03C reconsideration)

The findings, measurements, receipts and recommendation B above are unchanged. These corrections come from re-reading the saved outputs (`speechsource.json`, SHA-256 `ab15bb49…58f9`, and the per-stream packet logs). No evidence was modified.

1. **S-32 (eSpeak).** Section 3 states that no incorrect-but-attributable values occurred at T+640 or T+1280. That is wrong: eSpeak S-32 displayed "THIRTY" (value 30) at T+640 and "thirty two" at T+1280. There was one such value at T+640, in eSpeak's no-context condition. The tables were correct (eSpeak S at T+640: resolved 6, faithful 5).
2. **Unit of analysis.** The McNemar test treated the 80 items as independent, although each answer waveform appears in four conditions.
   - At the level of the 20 distinct answers, Kokoro was better on 16, eSpeak on 0, with 4 ties, at both T+640 and T+1280 (exact sign test p = 3×10⁻⁵, not 2×10⁻¹¹).
   - Answers correct in all four conditions at T+1280: Kokoro 17, eSpeak 3. The conclusion holds.
3. **Intervals.** "5/60 unresolved (2.8–18%)" treats streams as independent, but four of the five come from two answers.
   - Answer level: 3/20 answers had at least one T+640 failure (95% CI 3–38%).
   - 1/20 answers failed in all four conditions (0.1–25%).
4. **Answer, phase and alignment are confounded.**
   - Every answer had one waveform, one length and one phase, shared by all four conditions, so answer identity, phase and end alignment cannot be separated. Kokoro T+640 correct by phase: 20, 18, 15 and 20 of 20 for phases 0, 80, 160 and 240.
   - The 7 failures come from three answers by three mechanisms: late commitment (27 in three conditions, 89 in one), no-context word insertion (27, 89) and fusion with a prefix-neighbour operand (65 P).
   - Decoder updates fall at 480 ms and every 320 ms after. Each answer gets exactly two updates between its end and T+640, the last one 340–620 ms after the end.
   - Alignment alone does not explain 27: answers 24 and 32 had less post-end time (360 and 340 ms) and were committed on that update.
   - The phase pattern is unremarkable at the answer level: three failing answers fall in two or fewer phases with probability 0.56. It is not a confirmed phase effect.
5. **Context-dependent timing.** Commitment time for identical answer audio and identical alignment changed with context:
   - 89: +500 ms in three conditions, +820 ms in F;
   - 68: +240 ms with no context, +560 ms with context;
   - 42 and 51: +200 ms in numeric contexts against +520 ms otherwise.
6. **Overstated claims.**
   - "Preceding speech did not degrade Kokoro answers" should read: no detectable overall difference (T+640: 55/60 with context against 18/20 without; answer level 1 against 2 failures, p = 0.88, very low power). One failure was caused by preceding speech (fusion), and context shifted commitment timing in both directions.
   - "Every research family whose W is such a value loses all four context slots" is unsupported. Losses cluster by answer, phase and context, 89 lost 2 of 4, and the arithmetic arms were not tested.
   - "Late commitment is correlated by answer value" should read "by answer and phase together".
   - The cause is not latency alone: 27's waveform needed more post-end time than others.
7. **Simulations.**
   - The prospective grid (r, h) is hypothetical.
   - The "observed" rows plug in point estimates. The correlated-loss value h = 0.05 comes from a single answer and phase (27 at phase 160), with no allowance for having observed only 20 answers.
   - Phase and alignment are not modelled.
   - Shared waveforms across families limit generalization but not the bound's validity.
   - Fusion is predictable from the pools: about 5.1% of pool problems have a fusion-prone operand on one side, affecting two arms rather than the whole family.
   - The "≈0%" figure is the point estimate. Recommendation B rests on the prespecified rule, not on a precise infeasibility estimate.
8. **Commitment metric.** `commitment_ms` is the analysis plan's retrospective stable-from time, not a causal decision time.

## Erratum 2 (2026-12-19, closeout audit)

Appended after an independent reconstruction from the raw decoder logs (`closeout/audit/earlier/` on E:). All headline counts reproduce: 37/80 against 77/80, 36/41/1/2, McNemar p = 1.96 × 10⁻¹¹ (item level), "twenty seven" unresolved at T+640 in 4 of 4 conditions, and the Erratum 1 answer-level result 16/0/4 (p = 3.05 × 10⁻⁵). Recommendation B is unchanged.

1. **Kokoro's English phonemes came from espeak-ng, not from `lexicon-us-en.txt`.** The runtime was configured with both `lexicon` and `lang="en-us"` (`native.py`). In the sherpa-onnx v1.13.3 source, a non-empty `lang` is passed to the multi-language frontend as the voice, and any non-empty voice routes non-Chinese text to espeak-ng phonemization (`offline-tts-kokoro-impl.h`, lines 237–244; `kokoro-multi-lang-lexicon.cc`, `ConvertNonChineseToTokenIDs`). The lexicon is consulted only when the voice is empty. This was read from the tagged source, not traced in the installed binary. Consequences:
   - "every word must be in lexicon-us-en.txt (no espeak-ng fallback)" describes a coverage check that was run, not the path that produced the phonemes;
   - the selection tie-break in section 1 ("a pronunciation frontend independent of espeak-ng") did not hold as Kokoro was run, so it did not separate Kokoro from Matcha in practice;
   - the 37/80 → 77/80 comparison stands as measured: both sources then used espeak-ng phonemes, so the improvement is attributable to the acoustic model and vocoder rather than to the pronunciation frontend;
   - the same applies to Phases 03D, 04 and 05A. The homophone controls remain valid because each target waveform was synthesized once and reused byte-identically under both cues; the statement that the two spellings give "the same model input" through the lexicon (Phase 03D, section 2) is replaced by that byte-identity.
2. **Erratum 1, item 5, has two descriptive errors.** Answer 89 committed at +500 ms in two conditions (L, P), not three; S-89 never resolved. For answer 42 only P committed at +200 ms; F committed at +520 ms. The statement holds for 51.
3. **Hash suffix.** Section 6 cites `design-power-03c-observed.json` as `40b67e39…a7158`; the full digest is `40b67e39a01d5ecdd0633822f09f69c5f4bd0ef0c1d177dcb633876352d7a158`.
4. **Raw logs.** No earlier receipt hashed the per-stream decoder logs of Phases 03A–03D; only the summary files were hashed. The logs agree exactly with the hash-verified summaries. Their digests are recorded from this date in the closeout evidence ledger, which cannot establish that they predate the summaries.
