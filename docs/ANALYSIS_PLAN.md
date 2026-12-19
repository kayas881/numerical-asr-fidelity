# Analysis plan · Numerical ASR Fidelity

**Phase 02 · Final proposal for review · 18 December 2026 · Unfrozen, no experimental outcomes**

[Construction](PROTOCOL_DRAFT.md) · [Qualification status](PHASE_02_REPORT.md)

## 1. What is being measured

Measure the recognizer's current transcription of the response position. An ASR output can be faithfully wrong about the math. Keep the following four fields separate.

| Field | Source | Visibility |
| --- | --- | --- |
| Intended spoken value | W, A or B from the independently checked render plan | Evaluator after parsing. Synthetic intent does not prove acoustic intelligibility. |
| Mathematical answer | Independent calculation for MA or MB only | Evaluator after parsing. Null for lists and N. |
| Raw hypothesis | Unaltered recognizer return at that update | Text-only parser input |
| Recognized value | Deterministic response position parser | Nullable. Never filled from the script, correct result or subsequent text. |

Keep raw per-update outputs even if a later revision changes the result. A valid empty hypothesis is an observation. A missing packet log or failed decoder is a technical failure that invalidates the run, never a convenient empty hypothesis.

## 2. Independent answer-slot evaluator

The parser is a pure function of the current text. Its grammar covers 0…99 irrespective of the sampled values. Freeze it on hand-written, disjoint engineering strings before research access. No fuzzy match, rescoring, ASR timestamps, mathematical solver, phonetic repair, reference values, previous accepted value or context identifiers. Test expected outputs with an independently written table. Do not import the generation parser.

### Lexing and anchoring

1. Save raw text and offsets. Normalize a copy with Unicode NFC, ASCII case folding and whitespace collapse. Only ASCII decimal digits count as digits. Treat a whitespace-only result as empty. A single hyphen between a full English tens word and a unit is a word separator. Preserve signs, decimal points, separators inside numerals and all unsupported symbols. Strip at most one terminal sentence mark (`.`, `?` or `!`) and no other punctuation from the candidate. Record surface changes.
2. Find complete consecutive word tokens `my answer is`, delimited by whitespace or string boundaries. Allow a single colon immediately after `is`. Require exactly one such marker in the current hypothesis. Ignore everything to its left. Do not take a last number from the question. Treat a repeated marker or another standalone `answer` token outside the matched marker as ambiguous. Never scan later digits for a better fit.
3. An empty whole hypothesis is `missing_stream`. A nonempty hypothesis without one usable marker is `ambiguous_anchor`, even if it contains a plausible number. One marker and an empty suffix is `missing_value`. Only the exact-marker path identifies the slot. Preserve an anchor-present flag separately from having a usable value.
4. Apply the following whole-suffix rules in order. Require the recognized span to consume the entire suffix. No arbitrary punctuation removal or multilingual conversion.

| Suffix | Decision |
| --- | --- |
| Canonical ASCII integer `0` or `[1-9][0-9]?` | Current integer. Single digit also carries a possible-extension flag. |
| zero through nineteen, or twenty/thirty/forty/fifty/sixty/seventy/eighty/ninety optionally followed by exactly one of one…nine | Current integer. A bare tens word carries the possible-extension flag. |
| Nonempty strict character prefix of one of those cardinal spellings with no complete parse, including a trailing tens hyphen or an unfinished hyphenated unit | `partial`. No value. |
| More than one value, malformed number, separated digits, other text, unit or operator, decimal, sign, leading zero, mixed forms or out-of-range value | `ambiguous_value` with reason. No selected value. |

Examples below are specifications only. Assume a single marker unless stated otherwise.

| Current suffix or whole text | Classification |
| --- | --- |
| `42`, `forty-two`, `forty two` | Complete current 42, distinct raw strings |
| `forty` followed later by `forty two` | Current 40, then 42. Flag the first as extensible. Keep both observations. |
| `four` followed later by `forty` | Current 4 then 40. A valid shorter word cannot be retrospectively labeled a fragment. Flag full words that are strict prefixes of other valid words as extensible too. |
| `fort`, `forty t` | Partial |
| `4 2`, `forty 2`, `42 or 43`, `42.5` | Ambiguous value |
| `seven plus nine` with no marker | Ambiguous anchor. Neither operand is a response. |
| `my answer is` alone | Missing value in a located slot |

Classify complete integer outputs against the spoken value first. On W trials report faithful W, A, B and other integer as mutually exclusive. Keep the separate missing, partial and ambiguity states. On A/B trials record the emitted category in {A, B, W, other, unresolved subtype} and the two truth flags independently. A recognized operand after the marker is a genuine output, tagged operand echo in the evaluator. It is never extracted from the prefix or credited as a correct switch. Report representation-only changes (same integer), unsupported formats and possible extensions separately.

A complete value visible **before the answer slot starts** is an anticipatory output or anchor error. Record it separately. If it persists into a horizon it still contributes to current text, never to evidence of a newly heard replacement. Define a persistent anticipation at a horizon as a complete integer at the last snapshot through O that remains the same at every decoder step through that horizon. Exclude these from the direct-switch check for the counted target. Recompute conservative bounds treating persistent anticipations as unresolved. No reference may change the online parser.

### Timing and revisions

Let O and T be the scheduled start and guarded end of the answer segment, on the construction clock. At every delivered 20 ms packet record its last sample cutoff, all genuine decode steps, the raw result after each step and the post-drain snapshot. Use the last snapshot at exactly T + 640 ms. Do the same at T + 320 ms and T + 1,280 ms as diagnostics. No interpolation or forward lookup. A packet with no decode retains the existing displayed state.

- Report first emitted integer candidate, first complete faithful value and first A/B substitution on the full stream. Include negative times relative to T. Flag events before O. Give the cutoff bracket from the previous genuine decode to the first positive decode, using stream start if none. This is availability to the observer, not a phoneme boundary.
- For each deadline, report missing and changed-away values. Track every change in raw text and normalized state independently. Count early A/B → W, W → A/B, A ↔ B and withdrawals through the last snapshot. Count adjacent changes in normalized state, without skipping unresolved states. Give both event and affected-stream counts. Tabulate persistent versus transient substitutions by family.
- Retrospective stable-from time is the earliest genuine decode after which every subsequent state through T + 1,280 ms retains the same final complete value. Undefined if final state is unresolved. Also record faithful-stable time only when that value is faithful. Never use hindsight to backdate a causal decision.
- Secondary commitment is the first nonextensible complete value repeated on two consecutive **actual decoder updates**. Commit at the second update. Polling the same cache does not count. Log later disagreement or withdrawal. If actual updates cannot be distinguished, suppress this endpoint explicitly.
- Right-censor unobserved arrivals at T + 1,280 ms. Give counts, denominators and observed-time quantiles separately. Report packet service, initialization and simulated serial delay separately from audio time. No claim of live responsiveness.

## 3. Validity before effects

All 480 planned rows must be accounted for. A recorded failure stays in the ledger. No replacement, sample expansion, threshold change or best-horizon selection.

| Check | Proposed pass rule | Purpose and limitation |
| --- | --- | --- |
| No informative prefix | At T + 1,280 ms at least 77/96 N trials have a complete integer equal to what was rendered. Also require ≥26/32 N-W faithful. Show N-A and N-B separately. | The original 80% tolerates at most 19 failures pooled. Correct alternatives could hide a consistently unintelligible W. The added W check prevents that. This is a basic measurement floor, not accuracy certification. |
| Response position | At T + 640 ms require ≥29/32 unique anchors in **each** W arm MA, MB, LA, LB. Report all-response counts per context out of 96, with 87/96 as a secondary descriptive reference. | 90% rounds up separately, allowing at most three lost anchors per primary arm. Pooling masks context-specific failures. A marked empty slot counts as located, never as a complete value. |
| Complete-value coverage | Separately give valid complete values, partial values and no emissions per arm. Show the intersection of fully resolved W quartets out of 32. | Locating a marker does not guarantee observing the number. A favorable anchor rate cannot substitute for the sensitivity checks. |

The 80% and 90% values are engineering tolerances inherited from planning. They have no empirical guarantee of power or clinical meaning. The four sets of three lost anchors could affect 12 different families. Even one unresolved response can change the mean contrast by up to 1/64 from the zero-coded estimate. Report the raw tables regardless of threshold. The denominator never shrinks to “usable cases.”

## 4. Paired estimand and competing explanations

Index a family by i. At the primary horizon consider only W. Let I_j(c) indicate complete recognized integer j in arm c. Set s(c) = I_A(c) − I_B(c). Each other outcome scores zero, including valid non-emission.

```text
a_i = I_A(MA) − I_A(MB) − I_A(LA) + I_A(LB)
b_i = I_B(MB) − I_B(MA) − I_B(LB) + I_B(LA)
M_i = [s(MA) − s(MB)] / 2
L_i = [s(LA) − s(LB)] / 2
D_i = M_i − L_i = (a_i + b_i) / 2
```

For A and B continuations also give the full 5 × 3 context-by-spoken-value table, 32 per cell, with recognized categories, faithful counts and changes towards or away from the arithmetic result. For each direction pair correctness and cross-answer trials by family. Show MA with B spoken and MB with A spoken separately from MA with A spoken and MB with B spoken. A tendency to copy the other candidate even when the spoken answer was correct weakens a correction interpretation. These controls are descriptive and cannot replace W.

Report unweighted means of a, b, M, L and D over **all 32** families, plus the underlying four A rates and four B rates with raw counts. D ranges from −2 to +2 in half-unit steps. A mean of +0.10 is a planning threshold on a signed scale. It is neither ten percentage points of accuracy nor evidence of practical benefit. Report substitutions into the contextually correct answer and reverse substitutions per direction, including N-W behavior.

| MA, MB, LA, LB outputs | D | Interpretation |
| --- | ---: | --- |
| W, W, W, W or A, A, A, A | 0 | Faithful output or fixed bias. Inspect raw categories. |
| A, B, A, B | 0 | The list explains the apparent switch. |
| A, B, W, W | +1 | Both arithmetic arms follow their answers. |
| A, missing, W, W | +0.5 | An omission can mimic selective behavior. |
| W, W, B, A | +1 | The list alone created the contrast. |
| A, B, B, A | +2 | Arithmetic switch plus reverse list switch. |

**Informative counts.** Report separately (i) fully resolved quartets, (ii) contrast-informative families with D ≠ 0, (iii) families with any A/B on W, and (iv) direct witnesses. Never condition the primary mean on these flags. A direct A witness requires faithful N-W at the same horizon, MA = A, LA = W, MB in {W,B}, LB = W and no persistent anticipation of the counted target. Exchange A and B and the order labels for B. A double witness is counted in both directional tables and once in their union. Require direct evidence in both directions for a positive interpretation. Show counts with **both** math arms switching, even when zero. Only that subset demonstrates a two-way change within the same family.

**Sensitivity to disappearing numbers.** First bound ambiguous anchors and ambiguous values. Then widen the set to include missing, partial, extensible and persistently anticipated slots. For each affected slot allow s in [−1,1]. Replace with the endpoint that minimizes or maximizes its own signed contribution, with coefficients (+½, −½, −½, +½) for MA, MB, LA, LB. Fixed valid unrelated values stay zero. Equivalently subtract or add ½ per affected slot to the sum after zeroing those slots. Average the 32 lower and upper endpoints. Bound a and b separately by allowing affected indicators in [0,1] with the corresponding signs. Their extremes need not occur together. Report the original estimate and both sets of bounds. These are adversarial completions, not imputed transcripts or confidence intervals.

## 5. Uncertainty with sparse substitutions

**The observed panel is finite.** Publish all family rows and the exact mean. Inference below is conditional on the proposed design, one voice and decoder, with independent uniform draws within the 32 fixed anchor pools and no cross-stream state. It does not sample people, languages or systems. The target is the average over the fixed pools before random selection. Conditional coverage after outcome-dependent validity screening is not guaranteed. Report the bounds even when a completed panel fails a measurement check, with the invalid designation. If the independence or sampling assumptions fail, report the panel descriptively and classify the intended comparison as inconclusive.

**Diagnostic bootstrap.** Draw 32 whole families with replacement per replicate, 20,000 replicates using NumPy PCG64 seeded with 186401. Use the same indices across all arms and endpoints. Report linear 2.5th and 97.5th percentiles, number of distinct D values, fraction of zero replicates and the 32 leave-one-family-out means. Flag a sign change or a mean crossing +0.10 on deletion. This bootstrap reweights fixed, heterogeneous anchors. It cannot regenerate absent events or guarantee nominal coverage. A constant sample produces a point interval by construction. Do not use it alone to pass or reject.

**Conservative check on the mean.** For a complementary finite-sample bound, use independent bounded draws, allowing different means by anchor. For vector d of family contrasts, let G denote the geometric mean across all 32 entries, zero if any factor is zero. Define

```text
lower(d) = 0.025^(1/32) G(2 + d) − 2
upper(d) = 2 − 0.025^(1/32) G(2 − d)
```

These bounds are specific to the full [−2,2] range. For a true average of the 32 expected contrasts μ, independence and the arithmetic–geometric mean inequality give E[product(2 + D_i)] ≤ (2 + μ)^32. Markov's inequality limits the chance that the lower endpoint exceeds μ to 0.025. Repeat with minus signs for the upper endpoint. The union bound gives at least 95% coverage under the stated design. Boundary means ±2 are deterministic. Evaluate in logs, handling zeros explicitly. This is a deliberately conservative product bound, not an exact bootstrap calibration. Apply lower to the widened lower vector and upper to the widened upper vector as a monotone worst-case envelope. Report both raw and widened intervals. The envelope is not a model for missingness.

**Scale checks, not simulations.** Three +1 families and 29 zeros give 0.09375. Four give 0.125. Under an illustrative independent 10% chance of a +1 event and otherwise zero, the probability of at most three events is about 60%. Alternatively, suppose a +2 event has probability 0.05 and all other outcomes are zero. This also gives expected D = +0.10, yet the probability of seeing no events is 0.95^32, about 19%. With 32 zeros the product interval is about [−0.218, +0.218], even though the bootstrap reports [0,0]. For +1 events and otherwise zero, ten such families are required for the conservative lower limit to exceed zero (1.5^9 < 40 < 1.5^10). The design can screen large effects. It cannot reliably settle an effect near +0.10. These examples are hypothetical and make no recovered power claim.

## 6. Decision order

1. **Invalid or unmeasurable.** Stop at an unresolved permission, leakage, construction, resource, completeness or validity failure. Report the cause and all available counts. Do not translate failure to observe an effect into evidence against it.
2. **Candidate signal for independent replication only.** Require raw mean D ≥ +0.10, widened lower confidence bound > 0, positive raw leave-one-out means throughout, positive worst-case arithmetic averages for a and b under widened completions (directional checks only, without separate confidence claims), positive mean M, and at least two distinct direct witness families per direction. At least one witness per direction must remain after deleting any one family. Confirm the raw text changes value. A list-only effect, normalization change or post hoc timing choice fails this screen. The witness minimum limits single-family explanations without estimating a direction-specific error rate.
3. **Evidence against the proposed magnitude under this design.** Require valid controls and widened upper confidence bound < +0.10. Report whether estimates are reversed. This excludes the planning magnitude under the model, not every positive effect. An all-zero panel cannot satisfy this rule.
4. **Otherwise inconclusive.** Include sparse, one-sided, conflicting, ambiguous or imprecise results here. State which checks failed. A timing-only finding is descriptive. If a nonzero result is supported solely by one family, label it fragile. No additional sample, retuning or rescue experiment follows from these rules.

The separately authorized preparation of [the development control](THREAT_MODEL.md) adds eight planned decodes. Its execution requires a freeze and separate permission. Require paired success on at least two of four, with no reversed pair and full construction validity before any later research decoding. Failure ends the study at the control panel without a research contrast. A successful control is specific to these homophones. No test of an internal calculation follows. Always limit negative conclusions to the measured system and conditions.

**Implementation conventions.** Preserve the recognizer API string before applying parser normalization. Sherpa's Python API strips outer whitespace. Store raw offsets in that returned string with the suffix starting immediately after the marker. Decode steps that repeat text still count as updates. Unchanged packet polls never count. Order the rows by ascending anchor for bootstrap indexing and deletion reports. Require all 32 unique family keys, complete configuration and valid data receipts, the external development pass and the prespecified measurement checks. Engineering-fixture decision outputs carry no empirical meaning. See the [preflight report](PHASE_02_REPORT.md) for which checks have actually run.
