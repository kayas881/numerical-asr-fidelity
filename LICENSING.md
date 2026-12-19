# Licensing

Copyright 2026 Ayan Salmani (Independent Researcher, India), for the original material
in this repository and its release assets.

| material | licence |
|---|---|
| source code (`src/`, `tools/`, `tests/`, `examples/`, `report/scripts/`) | Apache-2.0 (`LICENSE`) |
| report, figures, documentation, aggregate CSVs (`report/`, `figures/`, `docs/`, `results/`) | CC BY 4.0 |
| frozen specifications (`configs/`) | CC BY 4.0; hashes in the reports refer to these exact bytes |
| supplementary records (`naf-supplementary-v1.0.0.zip`, release asset) | CC BY 4.0 for the author's material; see its README for the third-party items it quotes |

Aggregate results and transcripts derived from Canary-Qwen-2.5B output carry NVIDIA's
CC-BY-4.0 attribution (see `NOTICE`).

## Datasets (published separately on Hugging Face)

| dataset | content | terms |
|---|---|---|
| [kayas/numerical-asr-fidelity](https://huggingface.co/datasets/kayas/numerical-asr-fidelity) | transcripts, classifications, family metadata | CC BY 4.0 |
| [kayas/numerical-asr-fidelity-audio](https://huggingface.co/datasets/kayas/numerical-asr-fidelity-audio) | the original Kokoro-82M audio (AI-generated), noise tokens, linked metadata | CC BY 4.0, limited to rights the author holds, no warranty (see its `LICENSE.md`) |
| [kayas/numerical-asr-fidelity-espeak](https://huggingface.co/datasets/kayas/numerical-asr-fidelity-espeak) | eSpeak NG engineering audio | GPL-3.0-or-later, with the eSpeak NG 1.52.0 source as corresponding source |

**Kokoro audio.** The weights of Kokoro-82M are Apache-2.0, and neither its model card nor
the licence places terms on generated audio. The model card says the training data included
synthetic audio from closed providers. The source of the `af_heart` voice has not been
disclosed by its author. The audio dataset is therefore labelled as AI-generated
throughout. It states this provenance, licenses only the rights the author holds, makes a
voluntary (non-binding) request not to use the recordings for voice cloning, and offers a
takedown route.

**eSpeak NG audio.** eSpeak NG builds speech partly from recorded sound fragments that
are part of its GPL-licensed source, so its output is released separately under
GPL-3.0-or-later, together with the corresponding source.

## Not included

- **Model weights, wheels and the sherpa-onnx package.** Obtain them from their
  publishers at the revisions recorded in `configs/`. The sherpa-onnx package bundles
  espeak-ng data under GPL-3.0 and is not re-hosted.
- **Credentials, account configuration and machine-specific details.** In prose
  documents and the supplementary records, local paths, the host name and account names
  are replaced with placeholders such as `<DATA_ROOT>` and `<REPO>`. The frozen
  specifications and code were copied byte for byte.
- **Phase 02.5 smoke-test fixtures**, which were stock test files of a third-party
  runtime and unrelated to the findings.
