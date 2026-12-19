# Literature review and overlap assessment

**18 December 2026 · Targeted review for protocol development**

## Decision

There is a reason to test the **interaction between a changed calculation and operand order**. There is little reason to run another comparison of an answer alone versus an answer with a question. A generic context effect would largely reproduce existing evidence. The most useful prospective result would be a table showing what was said, which unspoken answer became correct, how the matched list behaved and when each substitution appeared or disappeared.

This is a case for a system-specific diagnostic. Priority, generality and publication value are open. No new model results were obtained.

## Closest comparison

[Al-Ali, Marew, Hamed and Aldarmaki, CARB](https://arxiv.org/pdf/2611.41260), Table III, section V and figures 5–6, is the main overlap risk. The authors append a recorded response to its spoken context, transcribe the combined signal and locate the answer with alignment. They also transcribe the answer alone. They measure preservation of intentionally wrong answers and substitutions towards an expected answer. Their comparison shows that better overall word accuracy can coexist with more overcorrection.

Three limits matter for our reading. Table III's 2,244 entries include 217 incorrect responses and 50 numeric responses. Those are marginal totals. The numeric-and-incorrect intersection cannot be inferred. The paper's answer slicing and aggregate results do not supply a response-slot time series for our recognizer. Its reported context effect cannot establish a mathematical effect in these stimuli.

| Dimension | CARB comparison examined | Proposed test | Consequence |
| --- | --- | --- | --- |
| Same response waveform | Present with and without context | Present across five arms | Reuse alone adds no novelty. |
| Error direction | Faithful versus expected answer | A and B exchange mathematical relevance while W stays fixed | A fixed acoustic preference should cancel. |
| Non-arithmetic control | Response alone in the principal ablation | Two ordered lists plus a silence prefix | Estimate how much of the order effect survives without operators. |
| Endpoint | Answer-level transcription after alignment | Current slot at declared audio cutoffs and revision history | Distinguish a transient guess from a persistent substitution. |
| Coverage | Multiple speakers, accents and systems | One synthetic voice and one recognizer | The proposed test trades breadth for control. |

These are differences from the experiment reported in CARB. They are not assertions about every possible use of its dataset.

## Other work that changes the design

### Faithful transcription and predictable answers

- [Alderete, Hui and Mohan, Evaluating ASR robustness to spontaneous speech errors](https://arxiv.org/abs/2508.13060) distinguish faithful transcription, correction and other errors in WhisperX. A correction can preserve intended meaning in their setting. A deliberate wrong numeral here has a defined spoken reference, while the speaker's intent remains unknown. Keep all three outcomes separate.
- [Park, Intent vs. Surface](https://aclanthology.org/2026.bea-1.23/) examines how recognition can mask pronunciation errors. [Prompting Whisper for Improved Verbatim Transcription and End-to-end Miscue Detection](https://arxiv.org/abs/2505.23627) addresses departures from expected reading. These tasks make expected-text bias a credible rival. Neither establishes a substitution towards the solution of a calculation.
- [Kanda, Yoshioka and Liu, Factual Consistency Oriented Speech Recognition](https://arxiv.org/abs/2302.12369) optimize agreement with transcript references. This differs from checking whether the utterance is mathematically true. A false spoken relation can have a perfectly faithful transcript. No learned judge should set the answer reference.
- [Robertson, Penn and Dunbar, Quantifying the Role of Textual Predictability in Automatic Speech Recognition](https://arxiv.org/abs/2407.16537) investigate context use relative to acoustics. [Mohebbi et al., Homophone Disambiguation](https://aclanthology.org/2023.emnlp-main.513/) study grammatical cues for acoustically identical forms. These motivate a separate cue-sensitive control. A changed homophone spelling would only demonstrate contextual sensitivity in that task.
- [Jiang et al., Interactive ASR](https://arxiv.org/abs/2605.29430) consider iterative semantic correction. The present test inspects the unedited recognizer stream. Downstream editing would introduce another cause of substitution.

### Numbers and spoken mathematics

- [Peyser et al., Improving Performance of End-to-End ASR on Numeric Sequences](https://www.isca-archive.org/interspeech_2019/peyser19_interspeech.html) use synthetic number data and investigate written-domain performance. Synthetic numbers and exact number scoring are established techniques.
- [Huber and Waibel, Handling Numeric Expressions in ASR](https://arxiv.org/abs/2408.00004) show why context can change the appropriate written format. [Kacprzak and Fraś, The Hidden Cost of Digits](https://arxiv.org/abs/2609.21084) examine normalization effects in Polish. [Dual-Form ASR](https://arxiv.org/abs/2609.02901) addresses spoken and written forms in Chinese. Keep both raw strings and normalized values. Their language-specific results do not set English thresholds.
- [Baumgartner et al., VoiceCodeBench](https://arxiv.org/abs/2608.28916) evaluate exact structured-token preservation in batch and streaming systems. Their work weakens a claim based on exact recovery alone. Our proposed unit is the paired change in the specified answer slot under matched acoustic continuations.
- [Towards Spoken Mathematical Reasoning](https://arxiv.org/abs/2505.15000) evaluates solving spoken mathematical problems. [Speech-to-LaTeX](https://arxiv.org/abs/2508.03542) concerns formula transcription. A system rewarded for producing the correct solution could erase the mistake this study needs to preserve. These tasks have different reference objects.

### Incremental recognition

[Baumann, Atterer and Schlangen](https://aclanthology.org/N09-1043/) and [Addlesee, Yu and Eshghi](https://aclanthology.org/2020.coling-main.312/) establish incremental timeliness and correctness as separate concerns. [Shangguan et al.](https://arxiv.org/abs/2006.01416) examine partial-result instability. [FastEmit](https://arxiv.org/abs/2010.11148) targets emission latency during training. [Earlybird](https://arxiv.org/abs/2611.14421) illustrates explicit prediction before completion. These precedents rule out treating first appearance or stability curves alone as the contribution. Log the observable text at each cutoff, separately annotate hindsight stability and avoid equating an early prediction with sufficient sound.

### Why the earlier project is insufficient

The [public CPI results](https://github.com/kayas881/cpi-research/blob/v0.2.0/docs/results.md) count a matching number anywhere under a deadline, including possible question mentions. [Its protocol](https://github.com/kayas881/cpi-research/blob/v0.2.0/docs/protocol.md) acknowledges prior cohort exposure. It supplies neither a controlled change of the expected answer for identical response samples nor an independent acoustic endpoint. No CPI row is a fresh replicate here.

## Statistical references and search limits

[Hesterberg](https://arxiv.org/abs/1411.5279) discusses bootstrap limitations. [Waudby-Smith and Ramdas](https://arxiv.org/abs/2010.09686) develop inference for bounded means. The [analysis plan](ANALYSIS_PLAN.md) derives a simple fixed-sample product bound directly and states its assumptions. These papers do not validate this particular design, threshold or sample size.

I rechecked the feasibility memo against the CARB full text, article records, selected papers, ACL Anthology, ISCA, arXiv full-text discovery, general web search and public CPI documentation. Search families included “ASR overcorrection incorrect expected answers”, “spoken arithmetic transcription counterfactual”, “ASR identical acoustic context homophones”, “ASR numeric expression normalization structured tokens” and “incremental recognition first occurrence stability emission latency”. I used original records over search summaries. Several comparisons rely on abstracts and task descriptions. Preprint claims remain author reports. No benchmark data, private ASR traces or participant material were accessed for this review.

This was a targeted search in English. Indexing lag, inaccessible publications, unpublished benchmarks and terminology differences leave overlap risk. Before any priority claim, trace CARB citations and inspect any close methods or supplements for the combination of a counterbalanced arithmetic switch, a matched non-arithmetic order contrast and time-resolved transcription of an identical response. If already established, abandon a novelty-led pilot unless a separately justified replication is wanted.
