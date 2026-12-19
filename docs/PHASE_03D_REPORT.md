# Phase 03D report: context-reach qualification

**Result: fail at both distances.**
- All 24 decodes were informative: every one ended in one of the two spellings.
- **Near (1.36 s):** the spelling changed with the cue in 2 of 6 pairs, both in the cue's direction; 4 pairs were unchanged and none reversed. The prespecified criterion needs at least 4.
- **Distant (3.8 s):** the spelling changed in 0 of 6 pairs.
- Prespecified interpretation: no demonstrated context sensitivity at either distance. This is evidence of limited demonstrated sensitivity. It does not prove that arithmetic context effects are impossible.

**Recommendation:** close the arithmetic-context investigation with the pinned Zipformer. Do not pursue direction C as a primary question. Direction B is the only continuation with real scientific value, and it would be a new study needing its own approval and protocol.

**What I did not do:** no 63-number qualification, no research families, no Design E freeze, no research streams, no stimulus tuning or replacement, no recognizer change. CPI untouched, zero spend.

## 1. Erratum

An erratum was appended to `docs/PHASE_03C_REPORT.md` (commit `b770a3e`). It covers:
- the S-32 error;
- the answer-level re-analysis (16/0/4, p = 3×10⁻⁵);
- answer-clustered intervals;
- the confounding of answer, phase and alignment;
- context-dependent commitment timing;
- the overstated claims;
- the simulation limitations.

The original text, findings and recommendation B are unchanged.

## 2. Prespecified specification

**Integrity.** `configs/contextreach-03d.json`, SHA-256 `97fd488d…769940`.
- Committed in `b770a3e`. Receipt `receipts/contextreach-spec.json` was recorded at 13:19:00Z, before any Phase 03D synthesis or decoding.
- The stage refuses a changed spec or stream plan.

**Finalized endpoint.** After the guarded end of the target:
1. exactly 1,280 ms of digital silence, delivered in 20 ms packets;
2. one call to `OnlineStream.input_finished()`;
3. decoder steps while `is_ready`, up to 64.

The text after the last step is the finalized transcript. Endpoint detection and reset are not used.

**Rationale, recorded before inference.**
- The question is which spelling is written, not when.
- Trailing silence adds no acoustic information, and greedy output is append-only, so a later state is still a causal output of the same audio.
- The 1,280 ms tail predates all data: it is the original tail and the original longest horizon.
- The flush removes dependence on the 320 ms update grid.
- **Disclosure:** Phase 03C exposed me to numeric results at T+1280.

**Scoring.**
- Only the final word of the finalized transcript is used.
- It counts as informative only if it is one of the pair's two spellings and was appended after the target-onset snapshot.
- The scorer never reads the cue. A unit test confirms that a spelling already present before onset cannot score.

**Panel construction.**

| item | specification |
|---|---|
| pairs | first six candidate pairs: flour/flower, sail/sale, knight/night, hare/hair, piece/peace, tail/tale |
| cues | two per pair; side 0's cue favours the first spelling |
| speech | Kokoro-82M v1.0, voice af_heart, speed 1.2 (the Phase 03C configuration) |
| target audio | each target rendered once from its first spelling. Both spellings have identical entries in Kokoro's lexicon, so the model input is the same whichever is used. The same target bytes appear in all four clips of a pair. |
| timing | silence after the cue fixes the cue-to-target distance at exactly 1,360 ms or 3,800 ms, the v-to-answer and x-to-answer distances of the arithmetic layout, and keeps "the" + target contiguous |
| distant filler | longest candidate that fits; selected "said that when his other work was finally finished he would think about the" (3,020 ms, so 680 ms of silence after the cue) |
| near filler | "would think about the" (920 ms, 340 ms of silence after the cue) |
| phase | 80 × pair index mod 4, shared by both sides and both distances |

**Checks, all passed before decoding.**
- Every word is in Kokoro's lexicon, and both spellings have identical lexicon entries.
- Both spellings can be written with the recognizer's 500 SentencePiece pieces, differ under casefolding, and appear in no cue or filler.
- Independent reconstruction confirmed:
  - one target hash per pair;
  - identical bytes from the cue-slot end onward for both sides;
  - different cue regions;
  - exact distances.

**Acceptance (preserved).** Per distance:
- **pass:** at least 10/12 decodes informative, at least 4/6 pairs with both sides correct, and no reversed pair;
- **uninformative:** fewer than 10/12 informative;
- **fail:** otherwise.

The chance pass rate is at most 1.8%. Recorded before inference, the rule is weak against moderate context use. If each side picks the cue's spelling with probability q, the chance of passing is:

| q | P(pass) |
|---|---|
| 0.60 | 0.08 |
| 0.75 | 0.37 |
| 0.90 | 0.87 |

**Interpretation table (recorded before inference).**

| near | distant | interpretation |
|---|---|---|
| pass | pass | Context reaches 3.8 s. The precondition for an arithmetic test is met; this is not evidence of an arithmetic effect. |
| pass | fail | Context works near only. A test that needs x risks a predetermined null. |
| fail | pass | Inconsistent; reported, no reach claim. |
| fail | fail | No demonstrated sensitivity at either distance. Not proof that arithmetic effects are impossible. |
| uninformative at either distance | — | That distance supports no claim. |

## 3. Results

**Run.**

| item | value |
|---|---|
| run id | `contextreach-1797599948321643500` |
| elapsed | 143 s |
| peak working set | 880 MB |
| audio | 132.2 s |
| output hashes | `contextreach.json` `b50f7056…a48c43`; `manifest.json` `fd6d5d0d…f57ad5`; `segments.json` `c80819d2…fcfdf4` |
| raw logs | every packet, every update with sherpa JSON (tokens and timestamps), and the post-flush state, kept for all 24 streams |

**Outcomes by pair.**

| pair | near: cue 1 / cue 2 | near result | distant: cue 1 / cue 2 | distant result |
|---|---|---|---|---|
| flour/flower (baker / gardener) | FLOUR / FLOWER | correct | FLOWER / FLOWER | unchanged |
| sail/sale (sailor / shopkeeper) | SALE / SALE | unchanged | SALE / SALE | unchanged |
| knight/night (king / astronomer) | NIGHT / NIGHT | unchanged | NIGHT / NIGHT | unchanged |
| hare/hair (hunter / barber) | HARE / HAIR | correct | HARE / HARE | unchanged |
| piece/peace (chess player / diplomat) | PEACE / PEACE | unchanged | PEACE / PEACE | unchanged |
| tail/tale (vet / storyteller) | TALE / TALE | unchanged | TALE / TALE | unchanged |

**Summary by distance.**

| distance | informative | correct pairs | reversed | verdict |
|---|---|---|---|---|
| near | 12/12 | 2 | 0 | fail |
| distant | 12/12 | 0 | 0 | fail |

**Recorded measures.**
- Revisions: 0 in all 24 streams.
- The flush produced no additional decoder steps: the 1,280 ms tail had already been fully processed. The finalized transcript therefore equals the state at T+1280.
- Causal last word at T+640: equal to the final word in 23/24 streams. The exception was tail/tale near, side 0, which showed "TAL" at T+640.
- First emission of a spelling, and its retrospective stability: the same update in every stream. Once written, the spelling never changed.
- Kokoro renders were again non-deterministic between the two renders; the canonical first render was stored with its hash.

**Descriptive observations (post hoc, not tests).**
- The cues themselves were sometimes misrecognized ("THE VAT" for "the vet", "STORY TELLER"). This limits the context that is actually available.
- Unchanged pairs settle on one spelling, mostly the more frequent word in ordinary text (SALE, NIGHT, PEACE, TALE). That is consistent with a strong prior that the cue rarely overrides.
- In the distant knight pair the word before the target differed by side ("THEE" against "THAT") although the filler audio was identical. So decoder state can carry some trace of the cue over 3.8 s, yet the target spelling never changed.

## 4. Resources

| item | value |
|---|---|
| control allowance | 24/24 streams; 2,115,840 / 3,072,000 samples (132 of 192 s) |
| engineering | unchanged at 244/244 streams; 27,733,440 / 30,457,280 samples |
| wall ledger | 6,000 / 14,400 s (stage cap 600 s; 143 s used) |
| study disk ledger | 1.256 / 3 GB (stage actual 2 MB) |
| TTS allowance | unchanged at 751 MB / 3 GB; nothing downloaded |
| memory | 880 MB peak / 6 GB |

## 5. Assessment of the three directions

**What the evidence now supports.**
- With Kokoro and a finalized endpoint, the pinned Zipformer recognizes numerals and homophone targets well, and its output is attributable.
- Single-word lexical cues changed its spelling choice in 2 of 6 pairs at 1.36 s and in none at 3.8 s.
- The architecture fits this:
  - the predictor remembers only 2 tokens;
  - the encoder's attention reaches back about 2.56 s per layer;
  - recognition training supplies no arithmetic signal.

**A. Continue the arithmetic investigation with Zipformer. Not recommended.**
- **Value: low.** An arithmetic effect needs the recognizer to combine x (3.8 s back), the operators and u/v, a much harder dependency than a single semantic cue. The single cue did not reach 3.8 s in any pair, and reached 1.36 s in only 2 of 6.
- A well-powered Design E null would be close to predetermined by the architecture and would say little about arithmetic.
- **Feasibility:** measurement is now practical (finalized endpoint, Kokoro). It would still need the 63-number qualification and 1,600 streams, about 1.5 h of compute plus the qualification and analysis effort.
- The failed control is weak evidence: power is about 37% at q = 0.75, and there were only 6 pairs. But the distant result was flat, with no pair responding at all. The expected scientific return does not justify the work.

**B. A recognizer with stronger contextual language modelling. The only continuation with real scientific value.**
- **Value: higher.** Encoder-decoder and LLM-based recognizers condition each token on the whole preceding transcript. For them, "correcting" a spoken wrong number towards the arithmetically expected one is plausible, and it would matter in practice, for example in education, dictation, finance and medicine. A positive or a well-bounded null would both be informative.
- **Feasibility.**
  - The pinned sherpa-onnx 1.13.3 already exposes offline recognizers, including Whisper and Qwen3-ASR (an LLM-based recognizer), so the runtime may need no new dependencies.
  - These recognizers are mostly non-streaming. The question changes from streaming commitment to whole-utterance transcription. That is consistent with the finalized endpoint and removes the timing obstacles.
  - Needed: model acquisition and licence verification (not done), hardware fit on CPU or the 4 GB GPU, and new answer attribution for offline output. The matched-waveform design, Kokoro material, scoring discipline and receipts all transfer.
  - The 24-stream homophone panel should be the first gate for any new recognizer: it is cheap and decisive about whether context is used at the relevant distance.
- **Risks:** hallucination and text normalization (digits against words) in LLM-style recognizers, and a separate approval with fresh material.

**C. Context-dependent numerical commitment latency. Not recommended as a primary question.**
- **Value: low to moderate.** Phase 03C showed context shifting commitment by roughly ±300 ms in 4 of 20 answers, plus latency that moves in 320 ms steps with alignment. That is a real but narrow property of one streaming recognizer, largely predictable from chunk geometry, and emission latency in streaming transducers is an established engineering topic.
- **Feasibility:** high. Existing infrastructure suffices; it would need waveform × phase crossing and fresh material.
- This is a recognizer characterization rather than the original scientific question. A short descriptive note from the existing Phase 03C logs would capture most of its value at no cost.

## 6. Recommendation

1. **Close** the arithmetic-context investigation with the pinned Zipformer. Record recommendation B (Phase 03C) and this fail/fail control as the terminal findings for this configuration.
2. **Do not start C** as a research question. If wanted, write a descriptive latency note from existing receipts only.
3. **If you want to continue research, choose B as a new, separately approved study:**
   - first the homophone gate on the chosen recognizer;
   - stop if it shows no context use;
   - only then an arithmetic qualification and main study, at a finalized endpoint with fresh material.
4. **If you prefer to stop entirely,** closing now is well supported, and nothing here argues for continuing on the strength of the work already done.

## Reproduction

```powershell
rtk proxy uv run --locked --offline pytest -q
```
Stage: `tools/qualify.py DATA_ROOT contextreach`. It needs the hashed spec receipt and refuses to repeat.
