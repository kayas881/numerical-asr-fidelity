# Changelog

All releases describe the same closed study. No experiment was rerun, no audio was
regenerated and no result changed after v1.0.0.

## v1.0.1 (19 December 2026)

A documentation and packaging correction after a post-publication audit.

**Documentation**

- The family contrast D is now explained precisely: what it measures, what cancels
  under additivity and which non-computational effects could also make it nonzero.
  The earlier README said D "is zero unless arithmetic context moves the transcript
  toward the correct answer", which overstated what the design isolates.
- Whisper's counting-arm errors are given in full: 64 omissions and one unrelated
  number among 65 errors, not "omissions" alone.
- The clean-speech result now states that 358 of 360 answers were locatable and all
  358 were faithful.
- The homophone result is reported separately for the near (1.36 s) and distant
  (3.8 s) cue positions wherever "6 of 6" appears.
- Calibration: estimated SNR70 (−3.0, −2.6, +0.7 dB) and applied levels (−3.0, −2.5,
  +0.5 dB) are now distinguished, with the prespecified 0.5 dB rounding rule.
- Report (`report/main.pdf`): the abstract, the calibration paragraph, the counting
  design paragraph and the data statement carry the same corrections. Figures,
  tables and every number are unchanged.
- New `checksums/` folder: exact published-byte checksums for v1.0.0 and v1.0.1, and an
  explanation of the 23 files whose working-copy hashes differ from the tagged bytes
  only by line endings.
- `examples/reconstruct_inputs.sh` uses `hf download` (huggingface_hub 1.x) and the
  v1.0.1 audio revision.

**Datasets** (Hugging Face, tag `v1.0.1`)

- Transcripts: the statistics table separates estimated and applied levels, gives the
  breakdown of errors and unlocatable answers, and `statistics.json` records these
  checks. The `noise_key` description is corrected: the answer audio and noise are
  identical only when `family`, `noise_key` and `snr_db` all match. Across the three
  recognizers each degraded family/noise group has three different answer waveforms.
- Audio: the same `noise_key` correction; `spoken_answer` is documented as null for
  the 24 homophone controls; `statistics.json` now accounts for the 75
  `engineering_phase03` segments. A new `engineering_checks` config holds the two
  pipeline check WAVs from Phase 04 and Phase 05A, which v1.0.0 omitted, each with
  its manifest entry, hashes and three engineering transcripts. They are kept
  separate from the 2,096 experimental recordings and 3,456 experimental decodes.
- eSpeak: unchanged.

## v1.0.0 (19 December 2026)

First public release: code, frozen protocols, phase reports with errata, technical
report, supplementary records, and the transcript, Kokoro audio and eSpeak NG audio
datasets.
