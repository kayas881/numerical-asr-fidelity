# Does a recognizer follow the arithmetic or the spoken number?

**Phase 02 · 18 December 2026 · Final proposal for review · Unfrozen**

[Engineering qualification and outstanding blockers](PHASE_02_REPORT.md). Direction and engineering preflight were authorized. Control decoding and research execution remain closed.

[Earlier design review](PROTOCOL_REVIEW.md) · [Evidence](LITERATURE_REVIEW.md) · [Scoring and inference](ANALYSIS_PLAN.md) · [Failure modes](THREAT_MODEL.md) · [Implementation contract](IMPLEMENTATION_SPEC.md)

## Question and scope

Suppose a speaker says “fifty-eight.” Change the preceding calculation so that the correct result changes from 52 to 48. Does the recognizer switch towards the newly correct number even though the answer waveform is identical? Would it switch just as often if the operands were merely read out in the same order?

The target is an **excess directional transcription shift** in one English streaming recognizer under controlled synthetic conditions. The null is no positive excess over the matched lists. A fixed preference, a switch shared with lists, missing words, or unchanged faithful output would undermine the proposed mechanism. Even a surviving shift would leave internal arithmetic, intent, intelligibility to people and generalization unresolved.

The [handoff summarizing the feasibility memo](STUDY_HANDOFF.md) motivates this comparison. CPI remains closed. No CPI timing windows, original speech, development examples, MIB material or model outputs enter the design. No intervention, training, human work or deployment is proposed.

## One family

Use the same synthetic voice throughout. A family consists of an anchor x, two distinct operands u and v, and three different spoken result values. For the illustration in the earlier memo, x = 50, u = 3, v = 1. That anchor is excluded from selection.

| Context | Prefix tokens | Example expected result | Continuations crossed with this row |
| --- | --- | --- | --- |
| MA | x plus u minus v | A = 52 | W, A, B |
| MB | x plus v minus u | B = 48 | W, A, B |
| LA | x then u then v | Undefined | W, A, B |
| LB | x then v then u | Undefined | W, A, B |
| N | Equal-duration digital silence | Undefined | W, A, B |

Every continuation is “my answer is” followed by one cardinal. W is the same incorrect answer to both calculations. In the illustration W = 58. The construction rule below is narrower than this illustration. List labels only index operand order. No-context means no informative prefix. The response marker is retained.

Keep **32 families × 5 contexts × 3 continuations = 480 research streams**. Only the four W recordings per family with spoken context enter the primary contrast (128 streams). N-W estimates fixed preferences. A and B provide 64 mathematically correct and 64 cross-answer incorrect arithmetic trials. List and silence trials have no arithmetic truth. All 15 siblings stay together. Never treat them as independent replications.

Add a separate [four-pair development panel](THREAT_MODEL.md) with eight streams. This gives exactly 488 planned decodes. After freeze and separate authorization, run that panel first. Require at least two both-correct pairs and zero reversed pairs. Stop on invalid construction or failure. Research decoding would still require its own authorization. No panel result enters a family contrast, selection procedure or method revision.

## Prospective family construction

No family has been sampled. All candidate choices precede ASR. The independent draw per anchor is essential to the analysis.

1. Use every integer anchor from 31 through 66 except 40, 50, 58 and 60. This gives 32 distinct midpoints. Enumerate ordered u,v in 1…17, u ≠ v. Compute A = x + u − v and B = x + v − u. Enumerate W strictly between A and B, excluding x. The anchor is also an operand. Require A, B and W in 21…89 with nonzero units. No target can equal an operand or either intermediate sum. Reject absolute target separations below two, including distances to W. A, B and W must differ from one another. No signs, decimals, homographic digits or alternative evaluation order.
2. A separate validator derives A and B by summing signed terms from the actual token plan using a separately maintained cardinal lookup. It also checks A + B = 2x, A − B = 2(u − v), factor counts, inequalities and list permutations. It never imports the output parser. Group by x, reject duplicates under operand reversal. W is interior, so the outer pair identifies the midpoint even if triplets are sorted. Individual values and some waveforms may recur across families. This is disjointness of problems, not vocabulary.
3. Use a fixed US-English phone proxy below. Standard unit-cost Levenshtein distance on phone tokens, divided by the longer length, gives dA = d(W,A), dB = d(W,B). Compare exact fractions. Within each x, sign of A − B, and closer candidate (A or B), drop ties in dA versus dB and rank by min(dA,dB), then |dA−dB|, then u,v,W ascending. Rank the distinct minimum distances within this cell. For k distinct distances, near uses the lowest floor(k/3) distance levels and far the highest floor(k/3). Keep all ties within an included level. Discard the middle. Require at least three levels and nonempty pools with strictly separated boundary distances. Draw uniformly over rows in the assigned tail, so a level with more rows receives more mass. Report all pool sizes and the absolute distance distributions. Relative tails do not certify acoustic similarity.
4. Block the anchors in ascending groups of eight. Within each block assign the eight combinations of larger answer (A/B), closer candidate (A/B), and proximity (near/far) once each. Order the combinations lexically, assign indices 0…7. Sort anchors within each block by the SHA-256 of UTF-8 `naf01-layout-v1|block|x`, breaking ties by x, using zero-based decimal block IDs without padding. Pair in order. For combination i in block b assign phase `80 × ((i+b) mod 4)` ms. Each combination occurs at every phase once. Each phase has eight families.
5. Only after all readiness conditions and explicit authorization, before any research synthesis, draw one 256-bit root seed from the OS once and record its hex and the design digest in a write-once local receipt. No seed shopping. Derive deterministic draws by HMAC-SHA256 keyed with those 32 bytes over ASCII `label|x|counter`, lowercase label, decimal integers from counter zero. For label `family` interpret the digest as a big-endian integer, reject the incomplete upper residue of division of 2^256 by pool size and take the remainder as the zero-based row. Uniform within each retained pool under the pseudorandom draw assumption. For stream order sort all 480 rows by keyed digest of `order|x|context|response` (context MA/MB/LA/LB/N and response W/A/B in uppercase), ties by the same ASCII message. Keep the seed, order, manifests and mapping strictly evaluator-side.
6. Before any decoding, archive the candidate counts, exclusions by reason, selected rows, pronunciation table, hashes, actual order and the independent arithmetic audit. The engineering audit covered all 256 anchor-by-stratum pools, with no draws. Recheck the full ledger against the reviewed code version. If any pool is infeasible, any duplicate arises or a construction check fails, **stop before inference**. No hand-picked substitutions. Review any new design under a new version. Apply the exclusion firewall using only authorized non-content exclusion keys if available. No reading or importing benchmark records. If external overlap screening is required but unavailable, stop pending review. External disjointness remains unverified.

### Phone proxy

Use uppercase tokens below with no stress, pause, hyphen or word-boundary token. Concatenate tens and unit sequences. These are design conventions for ordering, independent of both model vocabulary and synthesizer. They do not require an external dictionary.

| Unit | Phones | Tens | Phones |
| --- | --- | --- | --- |
| one | W AH N | twenty | T W EH N T IY |
| two | T UW | thirty | TH ER T IY |
| three | TH R IY | forty | F AO R T IY |
| four | F AO R | fifty | F IH F T IY |
| five | F AY V | sixty | S IH K S T IY |
| six | S IH K S | seventy | S EH V AH N T IY |
| seven | S EH V AH N | eighty | EY T IY |
| eight | EY T | | |
| nine | N AY N | | |

The memo's near/far proposal lacked a reproducible distance. Conditioning on proximity balances which alternative is easier to confuse. It also selects a restricted sample of compound numerals. Interior W makes ordinary numerical proximity a rival. Report numerical distances, common tens, repeated unit words, phone length and unit overlap with the last operand. Do not drop inconvenient families.

## Audio plan

Use only the proposed local resources in the [implementation contract](IMPLEMENTATION_SPEC.md). Render plain lowercase number words, no digit expansion by a front end. Render each distinct lexical segment once per voice and settings, including each complete multiword numeral as a unit. Cache the marker and operator segments in the same way. Resample each segment once, then copy PCM bytes. Never resynthesize an answer for another context, normalize a finished clip, time-stretch it or add context-specific processing.

At 16 kHz mono PCM16, one 20 ms packet is 320 samples. Place segments on this common schedule. The leading silence starts at zero. Add the assigned phase once to every listed numeric onset after it. Boundaries are half-open.

| Element | Start in ms | Allocated duration in ms |
| --- | ---: | ---: |
| Leading silence | 0 | 160 + phase |
| x | 160 | 1,000 |
| plus or then | 1,160 | 480 |
| u or v | 1,640 | 800 |
| minus or then | 2,440 | 480 |
| v or u | 2,920 | 800 |
| Inserted silence | 3,720 | 240 |
| my answer is | 3,960 | 900 |
| Inserted silence | 4,860 | 100 |
| Answer | 4,960 | Up to 1,400 |
| Digital tail | End of answer segment | 1,280 |

Start an occupied slot with the guarded segment, pad the unused right side with zeros. N replaces all five context slots with zeros. The 240 and 100 ms gaps are added silence. The audible pause also includes residual padding and quiet samples. Measure actual gaps. For the final answer, right-pad only to the next 20 ms multiple, using zero extra padding if already aligned. Call this endpoint T. The 1,400 ms cap includes padding. Maximum research duration is 7,880 ms. Check the same T, phase, packet origin, onset, tail, marker-to-end digest and standalone number digest across the five versions of each response. T is a construction boundary, never a measured acoustic word end. The development construction has a distinct 3,040 ms base onset and the same tail. The research maximum is 3,782.4 audio seconds and the development ceiling is 48 more.

**Before ASR**, independently check the following.

- Retain original WAVs and transformation receipts. Require a valid mono 16-bit header, the declared source rate, full reads and finite resampling. Reject full-scale input samples, nonfinite samples, saturation or any resampled peak at or above full scale before conversion. No automatic gain rescue.
- Locate first and last samples with absolute amplitude at least 32 PCM counts after resampling. Retain the span with 20 ms quiet guard on both sides, zero-extending missing guards. Flag possible truncation if the first or last 5 ms of the untrimmed native source exceeds −30 dBFS RMS. Round window lengths up to whole samples. Compute RMS dBFS against 32,768, with silence at minus infinity. Reject empty spans, fewer than 60 ms between crossings, occupied-span RMS below −45 dBFS or slot overflow. Save actual trims, added samples, RMS, peaks and joins. Measure gaps between the previous last and next first above-threshold sample, excluding both. These are signal thresholds, not voice activity labels. Thresholds are proposed engineering screens, not perceptual validation.
- Require a canonical English spelling round trip with a separately authored table and a nonempty engine phoneme trace for each segment. Flag unknown symbols, digit-by-digit rendering, collapsed distinct response pronunciations or identical waves for different targets. Compare normalized phone strings for intended tens and units against independently specified acceptable pronunciations before relying on segmentation. A diagnostic discrepancy is unresolved until explained without ASR. The proxy table alone is insufficient to certify eSpeak pronunciations.
- Reconstruct every composite from the segment ledger with an independent reader. Compare hashes and sample offsets byte for byte. For each matched arithmetic/list order, all samples outside the two operator slots must be identical. Check above-threshold duration and energy differences within those slots. Count samples with absolute PCM ≥32 and report sum of squared normalized amplitudes over the entire operator slot. Abort the study on unresolved rendering or permission failures, retain failed receipts and do not replace rows selectively.

### Pronunciation check before recognition

Use a second, separately transcribed English reference sheet for the audio audit. The design distances above stay fixed even if the engine pronounces a word differently. For reproducibility the following is the proposed acceptance grammar, untested on the pinned build. Obtain [quiet IPA output](https://github.com/espeak-ng/espeak-ng/blob/1.52.0/src/espeak-ng.1.ronn) with `-q --ipa=3` and the rendering flags except WAV output. Preserve the raw trace. Normalize to NFC, remove primary and secondary stress, vowel length marks, ties, underscores and whitespace. Preserve phonemes and their order. Compare the entire normalized string with the independently specified expansion for the exact intended words. Use the following alternatives, with parentheses around optional sounds. Spaces below separate words in the table, not extra phones.

| Words in order | Accepted reference forms in order |
| --- | --- |
| one, two, three, four, five, six, seven, eight, nine | wʌn, tu, θɹi, fɔɹ, faɪv, sɪks, sɛv(ə)n, eɪt, naɪn |
| ten, eleven, twelve | tɛn, ɪlɛv(ə)n, twɛlv |
| thirteen, fourteen, fifteen, sixteen, seventeen | θɝtin, fɔɹtin, fɪftin, sɪkstin, sɛv(ə)ntin |
| twenty, thirty, forty, fifty, sixty, seventy, eighty | twɛn(t)i, θɝti, fɔɹti, fɪfti, sɪksti, sɛv(ə)nti, eɪti |
| plus, minus, then | plʌs, maɪnəs, ðɛn |
| my, answer, is | maɪ, ænsɚ, ɪz |

Accept these local variants only. For /ɹ/ accept r, for /ɝ/ accept ɜɹ or ɜr, for /ɚ/ accept əɹ or ər, for /ɔɹ/ accept oɹ or or, for /eɪ/ accept ɛɪ. Allow ɾ in place of t immediately before final i in tens, ɐ in place of ʌ, and ə as the first vowel of eleven. Accept ɑ in place of æ in “answer”. Concatenate complete tens and unit plans for compound numbers. Check all distinct cardinals for collisions after normalization. Never infer content by picking the nearest candidate. An unrecognized variant stops the check for review. The grammar may reject a legitimate pronunciation. Any revision requires a new documented version before study outcomes, including independent review of spelling and pronunciation rules. A matching trace checks the front end only. It cannot verify the emitted sound by itself.

The repeated “then” controls number identity and order, while the mathematical operators differ in acoustics and meaning. Silent padding equates clock length, not speech rate or naturalness. The marker is odd after a list. These limits narrow the interpretation to the tested contexts. See [threat model](THREAT_MODEL.md).

## Observation schedule

Fresh state for every stream. Deliver only the next packet, drain all ready decoder steps, and log the current raw text, duplicates included. Track actual packet receipt and decoder-ready cutoffs separately. Score the last state available after processing all packets through **T + 640 ms**, even when unchanged or empty. Never peek at a later state. Also report T + 320 and T + 1,280 ms descriptively. No flush, endpoint reset, future padding, answer hints or rescoring. The 320 ms grid is a design convention based on earlier observations. Verify actual decode cadence separately. Compute actual step spacing from cumulative input samples. For periodic spacing, record O and T modulo that spacing relative to the first ready step. Otherwise report distance to adjacent ready steps. If cadence differs, stop any claim of four balanced decoder phases. Stop the paired analysis if compared streams differ in ready cutoffs for the same input length.

A different timing outcome, an interesting subgroup or a later correct word cannot rescue a failed primary screen. Apply [the decision order](ANALYSIS_PLAN.md) exactly as reviewed. The owner must separately authorize any study execution. No seed, model inference or outcome review was part of qualification.
