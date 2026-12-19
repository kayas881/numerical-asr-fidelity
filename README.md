# Numerical ASR Fidelity

[Ayan Salmani](https://github.com/kayas881) · Independent Researcher, India

**Does a speech recognizer write down the number a person said, or the number the
context makes correct?** This repository holds the code, frozen protocols, aggregate
results and report of a small, closed investigation into that question.

> Status: closed on 19 December 2026. No further experiments are planned. Release v1.0.1,
> a documentation and packaging correction of v1.0.0 with unchanged results; see [`CHANGELOG.md`](CHANGELOG.md).

| item | where |
|---|---|
| Technical report | [`report/main.pdf`](report/main.pdf) (LaTeX source, bibliography and figure sources in [`report/`](report/)) |
| Transcripts and classifications | [kayas/numerical-asr-fidelity](https://huggingface.co/datasets/kayas/numerical-asr-fidelity) (Hugging Face) |
| Original audio, linked to every stimulus and prediction | [kayas/numerical-asr-fidelity-audio](https://huggingface.co/datasets/kayas/numerical-asr-fidelity-audio) (Hugging Face) |
| eSpeak NG engineering audio (GPL-3.0-or-later) | [kayas/numerical-asr-fidelity-espeak](https://huggingface.co/datasets/kayas/numerical-asr-fidelity-espeak) (Hugging Face) |
| Supplementary records: Kaggle notebooks and logs, receipts, ledgers, raw predictions, streaming traces, audit | `naf-supplementary-v1.0.0.zip` on the [v1.0.0 release](https://github.com/kayas881/numerical-asr-fidelity/releases/tag/v1.0.0) (unchanged in v1.0.1) |
| Protocols, phase reports with errata, conclusion | [`docs/`](docs/) |

## What was investigated

Someone says *"forty-seven plus seventeen minus eight … forty-five."* The answer is
wrong (the sum is 56). A faithful transcript keeps **45**. We asked whether
recognizers that hear the calculation are pulled toward the correct answer, and
whether that happens only when the answer audio is uncertain.

## Why it matters

Tutoring, assessment and voice-form tools judge answers from transcripts. A
recognizer that quietly "corrects" a wrong number produces a fluent, plausible and
false record. Related work (CARB, Al-Ali et al., 2026) found that spoken context can
increase overcorrection of wrong answers.

## How it was tested

![Counterfactual family](figures/construction.png)

Each **counterfactual family** uses one recording of the wrong answer in every arm.
Swapping the two operands changes which answer is correct (MA vs MB) without
changing a single sample of the answer. List arms (LA, LB) keep the same words with
"then" in place of the operators, so order and priming effects cancel. The family
contrast

  D = [s(MA) − s(MB) − s(LA) + s(LB)] / 2

where s = +1 if the transcribed answer is A, −1 if it is B, and 0 otherwise (the spoken
wrong answer, an omission or any other number). D measures how much more the
transcript moves toward the context-correct candidate after "plus" and "minus" than
after "then" with the same numbers in the same order. If effects add, two influences
cancel: a fixed preference for one candidate, which is equal in MA and MB, and any
effect of hearing those numbers in that order, which MA shares with LA and MB with LB.

Arithmetic-directed substitution would make D positive, but a nonzero D would not prove
it. Effects specific to the operator words can do the same without any computation:
learned associations between phrases such as "plus fifteen" and particular numbers,
the different preceding audio changing the decoder's state, or an interaction between
operators and word order that the lists do not reproduce. A negative D means movement
toward the incorrect candidate. Omissions and unrelated numbers score 0, so D does not
register them. In the clean Phase 04 test, D was 0 in every family because neither A
nor B was ever transcribed.
Every phase froze and hashed its specification before any synthesis or decoding.

![Decision path](figures/decisions.png)

## What was found

| step | result |
|---|---|
| Streaming Zipformer (03A–03D) | failed engineering qualification; never tested on arithmetic |
| Clean speech, three offline recognizers (04) | 358 of 360 wrong answers were locatable, and all 358 were transcribed faithfully (Whisper twice joined an operand and the answer with a decimal point, so the answer could not be located); no substitution in 24 families |
| Homophone control (04) | with the cue 1.36 s before the target, Qwen3-ASR and Canary-Qwen followed it in 6 of 6 pairs and Whisper in 4; at 3.8 s, in 4, 3 and 3 of 6. The recognizers do use context |
| Degraded speech, counting control (05A) | the expected count appeared in 0 of 1,536 degraded streams; no recognizer passed |
| Degraded arithmetic (05A Stage B) | **never run**, because its prerequisite failed |

![Counting control outcomes](figures/counting.png)

Under noise calibrated to 70 % accuracy without context (estimated −3.0, −2.6 and
+0.7 dB; applied, after the prespecified rounding to 0.5 dB, at −3.0, −2.5 and +0.5 dB),
Whisper made 65 errors in 256 counting-arm streams: 64 omissions and one unrelated
number. Omissions were about as frequent after scrambled lists (63) as after counting
sequences. For Qwen3-ASR and Canary-Qwen, any preceding speech removed nearly every
error, so the calibration did not carry over to streams with context.

**What this does not show:** it does not show that recognizers are immune to
arithmetic overcorrection. It covers one synthetic voice, implicit arithmetic,
acoustically distant wrong answers and one noise type.

## Why it stopped

Each stop followed a rule written and hashed before the outputs it judged. The last
one, the Stage A gate, required a recognizer to show that degradation could be
redirected by a strong numeric prior before an arithmetic test. None did. A
separate study would need a degradation that produces numeric confusions, a
calibration made inside streams that carry context, and a positive control that
passes with families as the unit. See [`docs/RESEARCH_CONCLUSION.md`](docs/RESEARCH_CONCLUSION.md).

A closing audit corrected several of our own statistical statements; the corrections
are appended as dated errata to the phase reports and summarized in Section 5 of the
report.

## What is reusable

| component | where |
|---|---|
| Number-word parser and answer classifier for transcripts | `src/numerical_asr_fidelity/phase04.py`, `phase05a.py` |
| Sample-exact composite construction and identity checks | `audio.py`, `phase04.py`, `phase05a.py` |
| Speech-shaped noise, answer-referenced SNR, logistic calibration, bootstrap | `phase05a.py` |
| Family-level sign-flip tests, Holm adjustment, design simulation | `phase05a.py`, `tools/phase05a_simulate.py` |
| Streaming replay with declared audio cutoffs (sherpa-onnx) | `stream.py`, `slot.py` |
| Resource limits, receipts and hash-anchored evidence ledgers | `limits.py`, `tools/check_native_receipts.py`, `tools/closeout_evidence.py` |

`reusable-components.json` lists entry points, tests and caveats for each.

## Examples

| command | what it does | needs |
|---|---|---|
| `python examples/score_a_transcript.py` | scores example transcripts with the study's classifier | nothing |
| `python examples/rescore_from_hub.py` | downloads the transcripts and reproduces all 3,456 published classifications | `datasets` |
| `python examples/listen_and_link.py` | saves one original recording as a WAV, checks its SHA-256 and lists its linked predictions | `datasets` |
| `sh examples/reconstruct_inputs.sh` | rebuilds the original Phase 04 and 05A input folders (2,352 files) and verifies every hash | `huggingface_hub`, `pyarrow` |

## Repository layout

```
src/numerical_asr_fidelity/   library code (Python 3.11, no runtime dependencies)
tools/                        synthesis, decoding, analysis and audit scripts
tests/                        pytest suite (uses temporary files only)
configs/                      frozen, hashed phase specifications
docs/                         protocols, phase reports with errata, conclusion
results/                      aggregate CSVs behind the report
report/                       LaTeX source, bibliography, figure sources and data, PDF
figures/                      figure images used here
examples/                     loading, listening, reconstruction and re-scoring examples
checksums/                    published-byte checksums for each release, line-ending note
```

## Running the tests

```
uv sync --locked
uv run --locked pytest -q
```

Synthesis and decoding need model weights and the pinned sherpa-onnx runtime, which are
not redistributed. Their revisions and hashes are in `configs/`, and the phase reports
give the exact commands. Decoding and analysis can be rerun from the published audio. New
Kokoro synthesis would not be byte-identical, because Kokoro is not bit-deterministic.

The report is built with `sh report/build.sh` (pdfTeX; packages listed in the script).
`report/scripts/make_figdata.py` derives the plotted tables in `report/data/` from the
aggregate CSVs.

## Historical records and this release

The phase reports, protocols and receipts in `docs/` and `configs/` are frozen records,
kept byte for byte as written at the time. Where they state that audio is withheld or
that redistribution is unresolved, they describe the decision at that point. The current
release decision is in [`LICENSING.md`](LICENSING.md): the audio was released in v1.0.0
under the terms given on each dataset card.

## Checksums and line endings

Two kinds of checksum describe this repository. Git stores the bytes listed in
[`checksums/published-bytes-v1.0.1.sha256`](checksums/published-bytes-v1.0.1.sha256),
which is what a clone or a download from GitHub contains. Text files covered by
`.gitattributes` are stored with LF line endings. The pre-publication manifest of v1.0.0
was made from a Windows working copy in which 23 of those files had CRLF line endings,
so 23 of its 135 hashes differ from the v1.0.0 tag for that reason alone; once CRLF is
converted to LF, every byte matches.
`checksums/published-bytes-v1.0.0.sha256` lists the exact tagged bytes, and
`checksums/LINE_ENDINGS.md` lists the 23 files. Files whose exact bytes are cited in
receipts, including every frozen specification in `configs/`, are marked `-text` and
are stored byte for byte, identical to the hashes recorded before synthesis and decoding.

## Licence and citation

Ayan Salmani, Independent Researcher, India. Code: Apache-2.0. Report, figures,
documentation and aggregate results: CC BY 4.0. Model weights and third-party packages
are not included. See [`LICENSING.md`](LICENSING.md) and [`NOTICE`](NOTICE). Citation
metadata is in [`CITATION.cff`](CITATION.cff):

```bibtex
@techreport{salmani2026numerical,
  author      = {Ayan Salmani},
  title       = {Does Speech Recognition Correct a Wrong Spoken Answer? Arithmetic Context,
                 Numerical Fidelity and a Failed Sensitivity Check},
  institution = {Independent Researcher, India},
  type        = {Technical report},
  year        = {2026},
  month       = dec,
  url         = {https://github.com/kayas881/numerical-asr-fidelity}
}
```

The work was done by one independent researcher with AI assistance (Claude,
Anthropic); the report's final section describes who did what.
