# Implementation specification

**Phase 02 · Engineering scope only · 18 December 2026**

See [preflight results](PHASE_02_REPORT.md) and [pinned metadata](../configs/pins.json). Native execution and acquisition remain outside this implementation check.

## Minimal offline pipeline

1. **Preflight.** Compare local byte receipts with the proposed pins below, in an isolated environment. Check effective licenses, loaded library identity, clock, output quota and dependency lock. No fallback downloads, CPI imports or network access. Use only nonstudy fixtures for contract tests. Record exact commands, machine, source hashes and effective settings.
2. **Plan.** The [construction plan](PROTOCOL_DRAFT.md) defines separate family selection and arithmetic validation. Write a private manifest with family, pool, distances, phase, arm, intended numeral, nullable expected answer and random order. Preserve the design, seed and validation receipts before rendering. Seal an analysis version before any development decoding.
3. **Render and verify.** Use eSpeak NG once per plain space-separated lexical segment with `-v en-us -s 175 -p 50 -a 80 -g 0 -w <file>`, default final pause, no punctuation or markup. Obtain phoneme traces separately with the same text and settings. Require 22,050 Hz mono PCM16 as a proposed input contract. Divide by 32,768 in float64. Use [SciPy resample_poly](https://docs.scipy.org/doc/scipy-1.13.1/reference/generated/scipy.signal.resample_poly.html) with up 320, down 441, Kaiser β = 5 and constant zero extension. Multiply by 32,768, round ties to even, reject overflow before PCM16 cast. Store a segment ledger with source, transformation, native and final sample counts, guard checks, offsets, PCM digests and acoustic diagnostics. Verify composite bytes independently.
4. **Observe.** In a separate worker, reuse immutable weights and create a new online stream per trial. Send only 320 float32 samples (PCM16 divided by 32,768) and rate per packet. No length, label, session path or completion hint. Attach opaque keys in the outer logger. Save packet number, cumulative samples, monotonic times, ordered decoder steps and text snapshots including unchanged states. For serial replay, service includes submission, drain and logging. With scheduled arrival at packet end, finish = max(previous finish, arrival) + service. Report initialization separately and simulate backlog within each stream from a ready decoder.
5. **Score once.** Parse text before joining references. Verify cardinalities, packet continuity, cutoffs, group integrity and hashes. Then compute the [paired tables and decision](ANALYSIS_PLAN.md). Store append-only receipts and atomically finalize outputs outside Git. Preserve failures. Never fill gaps from later text.

**Minimum tests for later implementation.** Independent arithmetic and spelling fixtures, ties and draw replay, wrong sample or operator swap, unknown phone, truncated tail, wrong phase, duplicate marker, partial word, early prediction, empty stream versus lost log, cached polling versus real updates, revision after commitment, reference mutation invariance, list-only contrast, direction swap, widened bounds, degenerate intervals and hard budget abort. See the [test suite](../tests) for the exercised subset. Native compatibility is still open.

## Resource appendix · Proposed pins

### Recognizer

Use the [June 2023 English streaming Zipformer export](https://huggingface.co/csukuangfj/sherpa-onnx-streaming-zipformer-en-2023-06-26/tree/672fbf1b30579d6585301139bb363f42a0ad4a24), commit `672fbf1b30579d6585301139bb363f42a0ad4a24`. Choose the longer of the 64/128 left-context options prospectively to reduce avoidable cue loss. This is a specific candidate within the memo's release, with no verified byte match to the earlier local installation. No comparison of exports. If the exact files are unavailable locally, stop for review.

| File | [Upstream identifier](https://huggingface.co/api/models/csukuangfj/sherpa-onnx-streaming-zipformer-en-2023-06-26/revision/672fbf1b30579d6585301139bb363f42a0ad4a24?blobs=true) |
| --- | --- |
| `encoder-epoch-99-avg-1-chunk-16-left-128.int8.onnx` | SHA-256 `563fde436d16cf7607cf408cd6b30909819d03162652ef389c2450ced3f45ac1` |
| `decoder-epoch-99-avg-1-chunk-16-left-128.int8.onnx` | SHA-256 `98da299f471e38bb4e1a8df579b8cc9122d6039576a77e357b3c60f17dd83b02` |
| `joiner-epoch-99-avg-1-chunk-16-left-128.int8.onnx` | SHA-256 `d944208d660d67c8d72cd2acaeac971fa5ceb8c80e76c1968148846fedd6e297` |
| `tokens.txt` | Git blob SHA-1 `b4d1bf82e68de1354f2a3f5fd51094d61d65c77c` |

Compare LFS object hashes with raw file SHA-256. Check tokens using Git blob framing without newline conversion and record a separate raw SHA-256. Metadata cannot attest to locally installed bytes. The export and [linked source model](https://huggingface.co/Zengwei/icefall-asr-librispeech-streaming-zipformer-2023-05-17/tree/e9bb301533e57188f8d0010a40e0ca55151dacdb) declare [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). Preserve attribution, license and applicable notices. [LibriSpeech](https://www.openslr.org/12/) has separate CC BY 4.0 terms. No training corpus is needed.

Use [OnlineRecognizer.from_transducer](https://github.com/k2-fsa/sherpa-onnx/blob/v1.13.3/sherpa-onnx/python/sherpa_onnx/online_recognizer.py), CPU, two threads, greedy_search, 16 kHz, 80 bins, low/high 20/−400 Hz, dither and blank penalty zero, normalize_samples true, snip_edges false. Endpoint detection, encoder reset and debug off. No hotwords, external LM, extra BPE file, rewrite rules or final flush. Keep remaining pinned defaults and record resolved settings. Measure actual decode cadence rather than assuming the export name specifies a time in milliseconds.

### Windows x64 runtime

[CPython 3.11.15](https://docs.python.org/3.11/license.html) under PSF terms. Proposed separate study lock with uv 0.11.21. The current workspace lock covers setup only. Wheel digests below are registry metadata. No installation was performed.

| Registry file | Main license | SHA-256 |
| --- | --- | --- |
| [sherpa_onnx-1.13.3-cp311-cp311-win_amd64.whl](https://pypi.org/project/sherpa-onnx/1.13.3/#files) | Apache 2.0 | `84cffcf1fc534d15fbcfe0274ca1c484b4f0bdc9a8a4615a9dd20b60fde0120a` |
| [sherpa_onnx_core-1.13.3-py3-none-win_amd64.whl](https://pypi.org/project/sherpa-onnx-core/1.13.3/#files) | Apache 2.0 | `c0422955d525244599c7d1b57198ff5c9644cec021bf82f7a1067bfe44c34966` |
| [numpy-1.26.4-cp311-cp311-win_amd64.whl](https://pypi.org/project/numpy/1.26.4/#files) | BSD 3-Clause | `cd25bcecc4974d09257ffcd1f098ee778f7834c3ad767fe5db785be9a4aa9cb2` |
| [scipy-1.13.1-cp311-cp311-win_amd64.whl](https://pypi.org/project/scipy/1.13.1/#files) | BSD 3-Clause | `5713f62f781eebd8d597eb3f88b8bf9274e79eeabf63afb4a737abc6c84ad37b` |

The [sherpa-onnx source](https://github.com/k2-fsa/sherpa-onnx/tree/330609dab49be6ee8b30702918ca7abbbad1286a) [Windows build configuration](https://github.com/k2-fsa/sherpa-onnx/blob/v1.13.3/cmake/onnxruntime-win-x64.cmake) targets [ONNX Runtime 1.24.4, MIT](https://github.com/microsoft/onnxruntime/blob/v1.24.4/LICENSE). Verify the actual linked runtime and native library hashes, including bundled dependencies and notices. No extra Python ONNX Runtime package. A build recipe alone cannot establish the wheel contents.

### Synthesis permissions

Target the unmodified [eSpeak NG 1.52.0 Windows release](https://github.com/espeak-ng/espeak-ng/releases/tag/1.52.0), `espeak-ng.msi`, [source revision](https://github.com/espeak-ng/espeak-ng/tree/4870adfa25b1a32b4361592f1be8a40337c58d6c) `4870adfa25b1a32b4361592f1be8a40337c58d6c`, [built-in en-us](https://github.com/espeak-ng/espeak-ng/blob/1.52.0/espeak-ng-data/lang/gmw/en-US), no variant, MBROLA, custom dictionary or additional voice. [CLI reference](https://github.com/espeak-ng/espeak-ng/blob/1.52.0/src/espeak-ng.1.ronn). The release metadata inspected supplied no installer digest. Check provenance and record SHA-256 of the actual executable, DLLs and complete data tree, including `lang/gmw/en-US`, `en_dict`, `phondata`, `phonindex`, `phontab` and `intonations`. Verify effective data paths and no user overrides. The tag and language name alone cannot verify these assets.

**Private local use is supportable in principle.** The [project license](https://github.com/espeak-ng/espeak-ng/blob/1.52.0/README.md) is GPLv3 or later. [GPLv3 section 2](https://opensource.org/license/gpl-3-0) permits running the unmodified program and private use of covered works without conveying them. Use original prompts locally with a verified, lawfully obtained stock distribution. Unidentified components or conflicting resource terms stop execution.

**Redistribution remains unresolved.** The output clause depends on whether the output itself contains covered material. [The English phoneme source](https://github.com/espeak-ng/espeak-ng/blob/1.52.0/phsource/ph_english#L102) includes a waveform directive. Its presence alone cannot establish inclusion, protectability or rights in a particular rendering. Neither blanket GPL coverage nor automatic CC BY clearance follows. No audio distribution, license assignment or change to the prior CPI synthetic release decision.

### Enforce cumulative ceilings

One local CPU job, two recognizer threads, one numerical worker thread outside recognition, no concurrent synthesis or decoding. Zero paid resources, GPU or remote processing. Limit the entire execution to 7,200 wall seconds including validation, startup, development decodes if approved, failures, synthesis, scoring and writes. Maximum 4,000,000,000 bytes aggregate process-tree working set and 2,000,000,000 additional bytes including environment, caches and logs. At most 3,840 audio seconds and eight seconds per stream. Exactly 480 planned research decodes and [eight separate development decodes](THREAT_MODEL.md). Retain two working days for design and analysis. Reserve room for failure receipts, monitor peaks and elapsed time, and stop before exceeding any cap. The historical speed estimate does not establish fit.
