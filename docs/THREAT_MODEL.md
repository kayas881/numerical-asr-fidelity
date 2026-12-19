# Threat model and control review

**18 December 2026 · Final proposal · No development or research decodes**

The failure to guard against is attributing a transcription change to arithmetic when the same observations could arise from acoustics, output formatting, decoder timing or selection. [Protocol](PROTOCOL_DRAFT.md) and [analysis](ANALYSIS_PLAN.md) give the binding definitions if subsequently approved.

## How the design could mislead us

| Original problem or rival explanation | Proposed correction and falsifying observation | Residual limitation or stop |
| --- | --- | --- |
| W sounds like A regardless of the question. | Keep W bytes fixed, swap the correct answer and include silence. Constant A in all arms cancels. | One voice and a hand-specified phone metric cannot establish acoustic equivalence across voices. |
| Swapping operands changes recency, ordering or lexical priming. | Reuse exact operand samples at identical positions in each arithmetic/list pair. If the lists switch equally, there is no excess. | The operator words still differ from “then” in meaning, frequency, timing, phonetics and acoustic energy. |
| List and math cues elicit different expectations about answering. | Use the same neutral delivery, same carrier and same count of words between operands. Report the list term on its own. | “My answer is” sounds unusual after a list. A positive result could reflect familiar sequences or discourse structure. No claim of internal calculation. |
| Prosody or splicing identifies the condition. | Splice every arm, use shared segments, preserve guards and verify samples outside operator slots. Log pause and energy differences. | Isolated-word speech may reduce language sensitivity. Silent padding equalizes elapsed time, not voiced duration. |
| N starts after a long silence, changing decoder state. | Keep equal sample counts and no resets. Check each trial starts with new state. | N estimates confusion in this exact layout. It is not an untreated natural utterance. |
| A cue lies outside usable model memory. | Use a single declared left-context export, short contexts and measured packet logs. Audit marker and prefix recognition only after scoring. | An encoder setting cannot prove attention to earlier words. Weak context use remains a rival even with a clean audio audit. |
| Decoder chunk boundaries create apparent latency differences. | Match O, T and packet origin across each five-way comparison. Rotate onset phase by family. Save actual decode steps and effective phase. | Variable word length changes end phase across responses. The primary W pairing protects only within-family contrasts. |
| TTS renders a word incorrectly or drops its final sound. | Check spellings, phoneme traces, unique PCM, native tails, levels and independent reconstruction before decoding. | Shared synthesis resources can share errors. Without an independent perceptual assessment, report fidelity to the intended synthetic value. Stop if rendering is suspect. |
| An earlier operand is scored as the answer. | Require a unique response marker and whole suffix. Exclude operand/target equality by construction. Track predictions before the response. | Exact anchors can be deleted differentially. Publish anchor losses and worst-case completions. |
| A partial number is evaluated using the future. | Seal every raw update. Permit a shorter valid cardinal now, flag extendibility and keep revisions. | The grammar deliberately sacrifices recall for ambiguous forms. An unchanged prefix is not necessarily complete. |
| Text formatting produces fake corrections. | Preserve raw and normalized forms. Require an integer change. Run parser conformance checks independently. | Excluding mixed and unsupported forms can distort counts. Bound them both ways. |
| Missingness creates D, or a reverse list switch makes D positive by itself. | Require positive math contribution, directional witnesses, per-arm state counts and widened bounds. | Strict checks lose sensitivity. An inconclusive outcome is legitimate. |
| One anchor dominates, or 480 streams inflate certainty. | Analyze 32 family records with deletion diagnostics and bounded inference. | Anchors are designed. Repeated words and a shared model do not provide speaker or architecture replication. |
| Tuning during the pilot manufactures evidence. | Separate development inputs, freeze auditable hashes before research decoding, seal outputs and write every scheduled outcome once. | A revised cohort would need a new decision. No automatic reruns or substitutions. |
| Public licensing of one component is mistaken for permission for everything. | Record model, executable, dictionary, voice and stimulus provenance separately. Keep audio, traces and caches local. | Unverified resources block use. No redistribution clearance follows from this plan. |

## Separate context sensitivity check

A negative arithmetic result can be uninformative if the recognizer is insensitive to any earlier speech. [Controlled homophone work](https://aclanthology.org/2023.emnlp-main.513/) motivates a small **isolated development panel**. This checks recognition of a context-dependent spelling, not arithmetic competence or mathematical correction. The owner approved its inclusion and engineering preparation. Decoding remains unauthorized.

Use four English homophone pairs. For each pair synthesize the first listed word once, reuse exactly the same final audio in both clauses and make the prior context favor opposite spellings. Keep the same cue-to-target pause, target start, chunk phase and tail within each pair. Use phases 0, 80, 160 and 240 ms respectively. Use the same guards and sampling as the study. End each guarded prefix 240 ms before the fixed target onset at 3,040 ms plus phase, padding the beginning with silence. Allow 1,400 ms for the packet-rounded target and append 1,280 ms of zeros. Stop on overflow. Order the eight items by the SHA-256 of ASCII `control|pair|side` with zero-based decimal row and column indices for the two prefixes. Do not use digits, study arithmetic, “my answer is”, research families or the research parser.

| Same terminal sound | First prefix | Second prefix |
| --- | --- | --- |
| flour / flower | The baker sifted the | The gardener watered the |
| sea / see | The sailor crossed the | Open your eyes and you can |
| write / right | Pick up a pen and | At the corner turn |
| knight / night | The king rewarded the | The moon shines at |

Use the stress and separator normalization in the [audio audit](PROTOCOL_DRAFT.md) for this panel. Require both spellings to have identical normalized eSpeak phoneme plans in the chosen voice and a representable spelling in the model vocabulary. If either check fails, mark that panel invalid without replacing a pair. Use the same ASR settings. At T + 1,280 ms compare the terminal alphabetic token after case folding and removal of one final sentence mark. Preserve the raw transcript. Count a paired success only if **both** spellings follow their respective prefixes. Report both-correct, both-reversed, unchanged and other/missing counts over four pairs. Two or more paired successes with zero reversed pairs constitute a proposed capability check. This is a diagnostic convention with no significance claim. A success demonstrates a possible context response on these items only. A miss may reflect vocabulary, acoustic ambiguity, phrase naturalness or weak cue retention.

**Isolation and budget.** The planned panel adds eight development decodes and zero research rows. Keep a separate manifest, files, labels, process and analysis. No tuning from the outcome. After freeze and separate approval, run before the research cohort. Stop on invalid construction or a failed capability check and report an inconclusive diagnostic. No changing prompts, switching recognizer or importing those outputs into the research analysis.

The inherited plan budgets 480 research streams and 3,840 audio seconds. At most 480 × 7.88 + 8 × 6 = 3,830.4 seconds fits the time allowance. There are **488 total planned decodes**. The panel cannot be omitted, relabeled, expanded or swapped for research rows. The exact four-pair duration ceiling using assigned phases is 46.72 seconds. A failed control means this design did not establish the required contextual sensitivity. It cannot settle what other ASR systems can do.
