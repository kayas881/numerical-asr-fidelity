# Phase 02.5 · Native environment qualification

**18 December 2026 · Native runtime qualified on engineering fixtures. Hold the integrated protocol before freeze.**

The pinned Windows stack ran locally. Timing, memory and storage appear sufficient. The remaining decision concerns synthesized onsets. The specified screen flagged 11 of 49 disjoint segment fixtures, including five numerical items. For every flagged item the original WAV contained exactly what the engine returned. The reader currently rejects these items before resampling. Freezing it as written risks stopping the subsequent study for a normal engine onset. I kept the screen in place.

No family selection seed was drawn. There were **12 engineering streams, zero development controls and zero research streams**. No benchmark, human recording, training, external compute, distribution or CPI access was needed. The only external transfers were public metadata and incoming resources. Financial cost was zero.

[Prospective amendment](NATIVE_AMENDMENT.md) · [Original proposed protocol](PROTOCOL_DRAFT.md) · [Analysis](ANALYSIS_PLAN.md) · [Release pins](../configs/pins.json) · [Reproduction](NATIVE_COMMANDS.md)

## 1. Provenance and installation

I copied 28 preflight files to the external archive and hashed them before changing runtime policy. The prior receipts remain intact. The [amendment](NATIVE_AMENDMENT.md) preceded native inference. The original scientific thresholds, schedule, factor counts, score and uncertainty rules stand.

Everything new for the runtime is under `<DATA_ROOT>/native-025`. The local receipt paths below are relative to that folder. The project setup environment remains separate. The acquisition fetched 165,429,273 bytes from the recorded sources in 78.312 seconds. The offline environment creation and package install took 12.187 seconds. The installer cabinet was read directly. No system installation, elevation, PATH edit or security-setting change occurred.

| Resource | Verification performed |
| --- | --- |
| [Zipformer June 2023 English INT8 left-128](https://huggingface.co/csukuangfj/sherpa-onnx-streaming-zipformer-en-2023-06-26/tree/672fbf1b30579d6585301139bb363f42a0ad4a24) | Pinned commit `672fbf1b30579d6585301139bb363f42a0ad4a24`, three ONNX LFS SHA-256 matches, exact sizes and Git-framed tokens blob match. All four files total 72,654,782 bytes. The raw token SHA-256 is `49e3c2646595fd907228b3c6787069658f67b17377c60aeb8619c4551b2316fb`. |
| [eSpeak NG 1.52.0](https://github.com/espeak-ng/espeak-ng/releases/tag/1.52.0) | Official MSI SHA-256 `7f673c709ea5dd579d3b5ebb98688cc575328a6ab7438d2bc405b88cedaeafb9` matches the [Microsoft WinGet record](https://github.com/microsoft/winget-pkgs/blob/master/manifests/e/eSpeak-NG/eSpeak-NG/1.52.0/eSpeak-NG.eSpeak-NG.installer.yaml). All 443 extracted files matched cabinet content and declared sizes. The stock tree was hashed and rechecked. |
| [NumPy 1.26.4](https://pypi.org/project/numpy/1.26.4/) and [SciPy 1.13.1](https://pypi.org/project/scipy/1.13.1/) | Windows x64 CPython 3.11.15 venv. Pinned wheel SHA-256 and installed versions matched. Rehashed 937 and 1,451 hashed installed RECORD entries respectively. |
| [sherpa-onnx](https://pypi.org/project/sherpa-onnx/1.13.3/) and [matching core](https://pypi.org/project/sherpa-onnx-core/1.13.3/) | Both 1.13.3, exact wheel hashes, compatible dependency check, 17 and 20 hashed installed entries verified. The loaded extension and ORT DLL resolved within the isolated environment. |
| Loaded ONNX Runtime | Runtime API version 1.24.4. DLL SHA-256 `756c938b0f2d14c45c7ad469c6429041d7e905ee6c6ad6049aa67ce937567e97`. This matches the earlier cache receipt. |

**Version discrepancy.** The MSI ProductVersion field is 1.51.0. The independent WinGet manifest lists the same display version, product code and installer hash for release 1.52.0. The initial package-version guard stopped extraction. The corrected check requires that precise package identity. Both attempts to use the Windows CLI version flag returned 3221225477 with no output. The extracted library's `espeak_Info` returned 1.52.0 and the actual stock data directory. Each rendering specified that directory and `en-us` explicitly. No alternate voice, dictionary or MBROLA was used. Local use follows the [prior licensing assessment](IMPLEMENTATION_SPEC.md). Redistribution remains outside scope.

**Effective configuration.** I checked the complete native configuration object, including the exact model paths, CPU provider, two recognizer threads, greedy search, 16 kHz, 80 bins, 20/−400 frequency settings, zero dither, sample scaling enabled, snip edges disabled, endpoint detection off, encoder reset off, no external LM, hotwords or rewrite rules, and zero blank penalty. The Python binding lacked a direct provider property on the expected object. The original check failed before a stream was created. The revised check verifies the resolved configuration string from the binding and checks the loaded runtime separately. This verifies the requested thread setting. It does not imply a two-thread limit on every Windows service or helper.

## 2. Native synthesis

The worker rendered **35 isolated lexical checks and 14 unrelated phrase or word fixtures** in 11.580 seconds of measured per-item work including phoneme traces. No research calculation, selected research example or development sentence was synthesized. All 49 were mono PCM16 at 22,050 Hz. Each raw WAV and IPA trace is retained. No earlier CPI installation was used.

### IPA corrections

Before editing normalization I captured raw UTF-8, individual code points and the original parser failures. The [CLI documentation](https://github.com/espeak-ng/espeak-ng/blob/1.52.0/src/espeak-ng.1.ronn) describes underscores for mode 3. This particular Windows binary emitted **U+200D ZERO WIDTH JOINER in 24/49 traces**. Stress, length marks and spaces were already covered. The initial check recorded 14 failures among 28 applicable lexical forms. Standalone tens had been outside the answer-domain checker. They are now also tested as pronunciation primitives, without expanding eligible target values.

| Evidence from raw IPA and engine mnemonics | Restricted correction |
| --- | --- |
| Five produced `fˈa\u200dɪv`. Four had a joiner before the rhotic. | Remove U+200D along with established separators only. U+200B and U+200C remain unsupported. |
| Eleven began with U+1D7B and mnemonic `I#`. | Add the exact form `ᵻlɛvən` for eleven. |
| Thirteen and thirty used `3:` following the initial consonant. | Accept the specific forms `θɜtin` and `θɜɾi`, including that tens component in compounds. |
| The marker included the linking rhotic before “is”. | Add only the complete normalized marker `maɪænsɚɹɪz`. |

All **35/35** lexical plans then passed with distinct normalized traces. No nearest-match repair, unrestricted deletion of Unicode formatting or broadened answer parser was introduced. Negative tests cover dropped units, a swapped unit, unexpected invisible characters and incomplete marker forms. Passing this check establishes trace conformity only.

### Signal screening and timing

The original screen uses 111 samples at each end for the 5 ms RMS check. **38/49 passed production ingestion**, including 30/35 lexical and 8/14 unrelated fixtures. The 11 failures were all at the beginning. Every flagged tail was silent. The original raw audio was preserved.

| Flagged lexical item | First 5 ms, dBFS | Diagnostic guarded duration, ms |
| --- | ---: | ---: |
| eight | −25.37 | 339.1875 |
| nine | −28.18 | 476.5625 |
| eleven | −27.09 | 508.4375 |
| eighty | −24.77 | 371.5000 |
| eighty eight | −22.58 | 562.4375 |

The six other flagged strings were “a quiet garden lies beyond the gate”, “a wooden table stood near the window”, “a visitor arrived”, “after a long walk”, “and” and “or”. The initial direct-comparison worker exceeded the three-process job arrangement because a second venv redirector was spawned. The correction calls the same underlying Python 3.11.15 interpreter with isolated standard-library-only flags for that callback helper. No process limit was raised.

I independently captured each of the 11 complete waveforms through the [synchronous library callback](https://github.com/espeak-ng/espeak-ng/blob/1.52.0/src/include/espeak-ng/speak_lib.h) in a fresh process. **11/11 matched the WAV PCM exactly**, including sample counts and first samples. This rules out WAV writer loss relative to the synthesizer. Both paths share the engine. Neither proves complete perceived speech. All flags remain in the ledger. No flagged clip entered a decoder.

The independent diagnostic pass measured all 49 using the specified resampler, including the 11 held items for duration only. No full-scale sample or waveform collision occurred. Maximum resampled absolute amplitude was 21,529 PCM units. All 38 accepted guard hashes matched independent reconstruction. The measured maximum among the 17 small operands was 676 ms. The longest tested compound was 969.1875 ms. The marker occupied 753.5625 of 900 ms. “Plus”, “minus” and “then” occupied 396.6875, 477.375 and 437.6875 ms. **“Minus” has only 2.625 ms spare.** This is a feasibility check on the tested vocabulary. It cannot guarantee every future compound will fit.

Twenty artificial, non-arithmetic layouts used flower names across five context positions and four onset phases. Absolute reconstruction passed in all 20. Within each phase, the marker-to-end bytes and standalone target were identical across the five conditions. These composites were verified without ASR. They are engineering fixtures only.

## 3. Recognition and numerical qualification

Two successful initialization receipts measured 4.944 and 4.257 seconds including pinned checks and model creation. A separate failed configuration-inspection attempt was charged. Only the smoke stage accepted audio.

Six disjoint engineering streams were presented twice in varying order. Ten were 7.88 s each and two were 3.2 s each. All **12/12 produced text**. There were 1,363,200 samples or **85.2 of 160 permitted seconds**. Eight stream slots and 74.8 seconds were unused and have no automatic carryover into the research budget.

| Observed measure | Result |
| --- | ---: |
| Distinct, initially empty native stream objects | 12/12 |
| Exact repeated packet histories | 6/6 pairs |
| Submitted packets | 4,260 |
| Actual decoder steps | 258 |
| Polls without a step | 4,002 |
| First ready cutoff | 480 ms in every run |
| Subsequent intervals | 246/246 at 320 ms |
| Changed strings after first step | 108 |
| Whitespace-token prefix changes | 40 |
| Previously emitted character sequences withdrawn | 0 |
| Maximum simulated serial backlog | 52.908 ms |

Two streams had identical initial speech and different continuations. A third terminated at the shared 3.2 s boundary. Their first 160 packet histories agreed exactly, and the longer streams later diverged. This supports causal handling for these fixtures. It does not prove absence of leakage for all inputs. The effective decoder origin is 480 ms. The four planned 80 ms shifts still span a 320 ms period. Score the latest actual state at each requested horizon. Do not move a horizon to a more convenient step.

A change from “LI” to “LILAC” counts as a token revision without deleting raw characters. The tests separately exercise true withdrawals, commitment and later disagreement. Several unrelated words were mistranscribed. No numerical accuracy, homophone performance, recognition threshold or contextual effect was inferred.

The pinned NumPy PCG64 diagnostic used 20,000 whole-family resamples with seed 186401 on a fabricated vector. The first bootstrap took 0.0333 s. A second produced the same summary. An independent count-weighted calculation reproduced the D percentiles and zero mass. Index SHA-256 was `dbfa04b07a38b46ad4576b0c14827ce53245fdd381da6f1f1eb576928ffadece`. This fixed analysis seed is unrelated to any future selection seed.

## 4. Resources and forecast

| Scope | Measured |
| --- | ---: |
| Summed packet service including JSON encoding | 8.02917 s |
| Encoding within that service | 0.04204 s, about 0.52% |
| Post-loop validation and packet/timing writes | 0.08128 s |
| Per-stream initialization total | 0.00914 s |
| Full timed loops, including the preceding costs | 8.13576 s |
| Service real-time factor | 0.09424 |
| Loop real-time factor including writes | 0.09549 |
| Slowest individual loop real-time factor | 0.10191 rounded up |
| Packet logs and timing logs | 200,590 and 234,076 bytes |
| Smoke worker with validation, startup, loading and other checks | 20.281 s |
| Highest successful worker sampled aggregate working set | 259,538,944 bytes |
| Highest successful worker job commitment peak | 227,622,912 bytes |

Windows enforced a page-aligned job commitment limit of 5,999,996,928 bytes, child-count limit and kill-on-close. The parent supervised elapsed time and sampled working sets at approximately 25 ms intervals. The smoke worker recorded 679 polls. Short resident-memory spikes may be missed. Job figures cover workers and contained children. They exclude the supervising parent and acquisition utilities. The original allocation-denial and timeout regressions passed. Disk use was bounded by file-size checks, per-job reservations, immutable receipts, pre/post tree scans and output caps. This is application accounting, without a Windows volume quota. The final runtime tree occupied 720,627,751 logical bytes after receipt indexing. A conservative stage scan before the final index estimated 762,527,744 bytes with filesystem overhead. Transient installer memory and disk peaks were not continuously measured.

The ledger reserves **2,700/7,200 s**, including the earlier 1,500 s debit, 300 s for acquisition and setup, 780 s for supervised stage caps including both failed attempts, and 120 s for regression and receipt checks. Reserved storage is **1,045,094,208/3,000,000,000 bytes**. No failed attempt was refunded. Remaining planning capacity is 4,500 s and 1,954,905,792 bytes. These are conservative charges, separate from measured runtimes.

**Conditional forecast for 488 streams.** The existing maximum is 3,829.12 audio seconds. Observed aggregate loop speed projects to about 366 s. Tripling the slowest observed factor projects to 1,171 s rounded up. The following is a deliberately conservative allocation, with no new execution authority.

| Future work | Planning seconds | Basis |
| --- | ---: | --- |
| Verified loading and initialization | 180 | Two separate processes, startup and repeated file checks |
| Synthesis, phonemes, resampling and guards | 480 | Approximately 0.236 s per measured lexical or phrase render, with headroom for process and audit overhead |
| Construction, integrity checks and manifests | 480 | Independent enumeration and byte comparisons, including disk I/O |
| Recognition and logging | 1,200 | Above three times the slowest observed factor applied to maximum duration |
| Parsing, bootstrap, sensitivity and receipt checks | 480 | Includes full-table validation and retained raw logs |
| Contingency | 600 | Reserved for variability, no extra runs |
| **Total** | **3,420** | **1,080 seconds unassigned after existing charges** |

Projected storage reserves 500 MB for observation logs and ledger blocks, 250 MB for composites and native sources, 400 MB for analysis and scratch and 400 MB contingency. This leaves about 405 MB against remaining storage. Maximum composite PCM alone is 122,531,840 bytes. Single-stream working memory is unlikely to approach the cap on this evidence. Full-log retention and postprocessing could change it. Use bounded serial jobs and keep all guards active. Neither the timing projection nor memory measurements establish actual completion of the full workload.

## 5. Tests, evidence and decision

**77 automated tests passed in 6.48 s**, no skips or failures. The offline workspace check verified the original memo. The read-only receipt verifier rechecked 35 source digests, 199 evidence digests, the archived snapshot, all model and package bytes and the stock tree. The private index is `receipts/qualification.json`, SHA-256 `8477ed15da0977541d14b941c6387aa3d5e77b7b834e9723397098ba491c1e2f`. The [command guide](NATIVE_COMMANDS.md) locates each stage. Receipts and fixtures stay local.

**Hold before protocol freeze.** Model identity, offline compatibility, signal processing on clean fixtures, stream behavior, statistical execution and planning headroom have sufficient engineering evidence. The remaining issue is the boundary rule. The protocol calls for a flag and investigation. The implementation currently hard-rejects every crossing, even when the stock callback demonstrates that the WAV is intact. Leaving this unexamined could bias which operands survive.

My recommendation is to retain the −30 dBFS flag and consider a prospective, documented adjudication rule for engine-native starts. Require complete direct PCM equality, clean tail, matching pronunciation, successful guarded reconstruction and explicit flag retention. Even then, describe the reference as synthetic intent. The current implementation has **not** adopted this exception. If the strict rejection must stand, keep the study on hold. Do not filter or replace families, relax the threshold, run development controls or draw a research seed to find out whether the problem matters.
