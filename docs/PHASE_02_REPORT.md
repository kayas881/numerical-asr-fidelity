# Phase 02 · Engineering preflight and experimental qualification

**18 December 2026 · Hold before freeze. No control or research decoding authorized.**

The mathematical design is feasible. The signal and analysis code passed offline engineering tests. **The native pipeline is unqualified.** Exact model files, a verified stock English synthesizer and the complete Python environment are unavailable in the checked study locations. The full execution budget therefore remains unproven. No empirical ASR result exists.

[Final proposed protocol](PROTOCOL_DRAFT.md) · [Proposed analysis](ANALYSIS_PLAN.md) · [Development control](THREAT_MODEL.md) · [Implementation contract](IMPLEMENTATION_SPEC.md) · [Artifact pins](../configs/pins.json)

## 1. Scope and evidence

The owner approved the design direction and preparation of four homophone pairs. The plan now contains 480 research streams and eight separate development streams. The research unit remains the family. No selection seed was generated, no eligible family was drawn, no research continuation or development utterance was synthesized and **0 of 488 planned decoder runs** occurred. No CPI files, participants, MIB records, GPU, cloud jobs, paid resources or model downloads were used. Public metadata queries contained no study material.

**56 tests passed**, zero failures, errors or skips. Nine are earlier workspace checks. The remaining 47 cover this preflight. The tests use excluded anchors, artificial PCM, synthetic text states, dummy decoder steps and temporary files. A complete scoring ledger was exercised by reusing short, fabricated packet records for disjoint keys. The table check covered 1,440 stream-by-deadline cells without decoding a research or control item.

| Component | What was verified | What this cannot verify |
| --- | --- | --- |
| [Selection](../src/numerical_asr_fidelity/design.py) and [independent audit](../src/numerical_asr_fidelity/audit.py) | Exact agreement of two candidate enumerations, deterministic layout and key derivation on disjoint fixtures | No real seed, selected roster or external benchmark disjointness claim |
| [PCM construction](../src/numerical_asr_fidelity/audio.py) | Native header checks, quiet guards, signal levels, absolute reconstruction, hashes and paired identity at all four phases | Real eSpeak output, resampler numerics, actual slot fit and intelligibility |
| [Answer parser](../src/numerical_asr_fidelity/slot.py) | Every digit value 0–99, representative words, raw offsets, split words, ambiguity, missing and repeated anchors, operand-only text | Real marker survival, numeral coverage or rate of unrecognized forms |
| [Streaming](../src/numerical_asr_fidelity/stream.py) | Separate stream objects, 320-sample submissions, actual step versus cache distinction in a test double, backlog calculation, changed hypotheses and stable-from timing | Live provider, native state isolation, actual cadence, real-time performance |
| [Analysis](../src/numerical_asr_fidelity/analysis.py) | All 256 four-slot patterns over A, B, W and ambiguous, checked against exhaustive completions. Validity boundaries, leave-one-out, confidence limits, linear percentile arithmetic and decision cases | Actual PCG64 bootstrap draw path awaits pinned NumPy. No observed effect, coverage or power estimate |
| [Control](../src/numerical_asr_fidelity/control.py) | Exact wording, order, target reuse and eight layouts with artificial signals. Fictional spelling pairs test the decision. Invalid vocabulary, mismatched traces and changed target bytes are rejected | Actual terminal spelling reachability, phonetic identity and response to context |
| [Resource guards](../src/numerical_asr_fidelity/limits.py) | Cumulative charge arithmetic, no overwrite, pre-write reservation, Windows timeout and an allocation-denial fixture | Whole native process tree, third-party writes and strict instantaneous resident-memory enforcement |

The [worker library](../src/numerical_asr_fidelity/pipeline.py) separates rendering, observation and development scoring. The [native adapters](../src/numerical_asr_fidelity/resources.py) are present but unexecuted. Only the engineering worker can be launched through the supervisor. There is no research-run command, automatic model fetch or fallback version. Arithmetic validation and reference joins remain outside the recognizer. The parser only receives the returned string. The Python Sherpa binding trims outer whitespace before returning it.

## 2. Independent mathematical audit

One implementation loops over ordered operands and interior W. The other starts with the low answer, reflects it around the anchor, then constructs the needed operand difference. It uses a separately encoded phone alphabet, full edit-distance matrix, exact fractions, a separate spelling lookup and signed-term verification. Both implementations agreed on **every retained row in order** for all 32 × 8 pools. Multiplicity is by ordered candidate, including symmetric counterparts. None of these totals count speakers or research observations.

| First applicable disposition | Ordered candidates |
| --- | ---: |
| Outside range or zero unit | 27,984 |
| Operand or intermediate collision | 12,308 |
| Insufficient separation | 9,688 |
| Tied phonetic distances | 2,138 |
| Middle distance levels | 19,176 |
| Retained across all strata | 24,450 |
| Total considered | 95,744 |

All 256 pools were nonempty, with 18–318 candidates per pool. The 32 assigned pools contained 3,016 candidate rows in total, ranging from 18 to 246. There is one assigned combination per phase across the four blocks and eight anchors per phase. The phone metric ranks the design proxy only. Acoustic confusability has not been measured. Candidate enumeration never called the draw function on a study pool. No manifest of selected examples exists.

## 3. Failure tests and scoring interpretation

The suite deliberately changes operand order, arithmetic references, answer samples, slot lengths, timing and phoneme strings. It injects truncated WAVs, clipping, weak signals, lost and reordered packets, unexplained revisions, duplicated markers, malformed numbers, incorrect hashes, duplicate families, reversed development answers, exhausted budgets and attempted overwrites. The expected failures were observed. A polling-only fixture cannot earn commitment. A later replacement leaves the earlier state intact. A pre-onset prediction remains identifiable.

For the signed contrast, a list-only reversal can yield +1 while the arithmetic contribution is zero. One missing arithmetic response can yield +0.5. Neither passes the corroboration tests. In engineered arrays, four +1 families with 28 zeros give a point estimate of +0.125 and an inconclusive decision. Nine still fail the conservative lower bound. Ten direct double witnesses plus zeros pass the candidate rule in this idealized construction. With all 32 zero, the two-sided product interval is approximately [−0.217762, +0.217762]. A point bootstrap interval cannot settle the proposed +0.10 magnitude. These examples verify logic only.

The primary cut remains T + 640 ms. Require 77/96 late no-context faithful, 26/32 late W faithful and 29/32 located W anchors in each of four spoken arms. Keep all unresolved observations. The secondary cuts, reverse controls and deterministic commitment measures remain diagnostic. The full [analysis plan](ANALYSIS_PLAN.md) governs all decisions.

### Pronunciation revision record

No engine-dependent pronunciation exception was accepted. The Phase 01 finite alternatives were transcribed into a whole-string grammar, including the listed rhotic variants, vowel alternatives and flapped tens. Quiet IPA output is requested separately using [the pinned CLI convention](https://github.com/espeak-ng/espeak-ng/blob/1.52.0/src/espeak-ng.1.ronn). Synthetic symbol fixtures confirm handling of stress, length and separators. Missing units and unknown forms fail. This leaves a real compatibility check pending. Do not relax the grammar to obtain a passing result. Document any verified engine-specific discrepancy, lexical evidence, exact change and new tests before inference.

The only change to the earlier optional control proposal is its approved inclusion in the planned budget. The control stays separate. Two both-correct pairs and zero reversed pairs are required. A failure would leave contextual sensitivity unestablished for this design. It would not establish a general limitation of recognition systems. No replacement words, tuning, interpretation of scientific effects or research decoding follows a failure.

## 4. Runtime inventory and proposed resolution

The isolated interpreter is **CPython 3.11.15 x64**. The four proposed runtime packages are absent from its environment. The standard-library implementation and pytest run under the existing workspace lock. [Windows runtime requirements](../configs/windows-cp311.lock) pin release wheel hashes separately. [Machine-readable metadata](../configs/pins.json) contains filenames, revisions, exact byte lengths and digest types. Filenames and hashes were cross-checked against Phase 01 and public registry metadata. No package or binary was acquired.

| Required resource and upstream source | Published bytes | Local finding and resolution |
| --- | ---: | --- |
| [Zipformer English INT8 left-128](https://huggingface.co/csukuangfj/sherpa-onnx-streaming-zipformer-en-2023-06-26/tree/672fbf1b30579d6585301139bb363f42a0ad4a24) | 72,654,782 | All four files missing from study inputs. Stage the specified revision independently after authorization. Verify LFS SHA-256 and the Git-framed token blob, then record raw token SHA-256. |
| [eSpeak NG 1.52.0 Windows MSI](https://github.com/espeak-ng/espeak-ng/releases/tag/1.52.0) | 12,765,862 | Executable and stock data unavailable in the inspected locations. Verify installer provenance, actual binary, DLL, effective voice selection and full data tree before use. |
| [NumPy 1.26.4](https://pypi.org/project/numpy/1.26.4/#files) | 15,811,913 | Cache exposed 2.3.5 and 2.4.6. Require the exact wheel. |
| [SciPy 1.13.1](https://pypi.org/project/scipy/1.13.1/#files) | 46,196,227 | Cache exposed 1.17.1. Require the exact wheel. |
| [sherpa-onnx 1.13.3](https://pypi.org/project/sherpa-onnx/1.13.3/#files) | 2,235,034 | Expanded CPython 3.11 cache found. 13 of 13 hashed RECORD entries matched. |
| [sherpa-onnx-core 1.13.3](https://pypi.org/project/sherpa-onnx-core/1.13.3/#files) | 15,765,455 | Expanded Windows cache found. 17 of 17 hashed RECORD entries matched. |

The model revision is `672fbf1b30579d6585301139bb363f42a0ad4a24`. The encoder is 71,083,163 bytes, decoder 1,307,236, joiner 259,335 and tokens 5,048. Source sizes are from [revision metadata](https://huggingface.co/api/models/csukuangfj/sherpa-onnx-streaming-zipformer-en-2023-06-26/revision/672fbf1b30579d6585301139bb363f42a0ad4a24?blobs=true). The combined transfer estimate is 165,429,273 bytes including all wheels, or 147,428,784 bytes if both cached packages can be independently authenticated and reused. Neither figure includes extraction, HTTP overhead or temporary files.

Search scope included the clean study input root, PATH, common program and download directories, Windows uninstall records, configured user caches, local Python environment and Hugging Face hub cache. No scan of the closed CPI repository, its data root or its environment was performed. Availability elsewhere is unknown.

The cached Sherpa API accepts all 18 explicit configuration keywords. Its core pins match the wrapper version. SciPy's declared NumPy range includes 1.26.4. The cached ONNX Runtime DLL reports Windows file and product version 1.24.4. Its SHA-256 is `756c938b0f2d14c45c7ad469c6429041d7e905ee6c6ad6049aa67ce937567e97`. The duplicate DLLs matched. RECORD checks establish internal consistency only. Reverify original wheel hashes and effective loaded DLLs before qualification. The MSI metadata provided no authoritative digest. Local hashing alone cannot establish authenticity. Keep the [stock-engine permission conditions](IMPLEMENTATION_SPEC.md) and all audio local. Nothing here resolves synthetic redistribution rights.

## 5. Resource decision

**Audio duration fits by construction. The full computational budget is unverified.** No rate from the historical CPI system was used as a measurement of this implementation.

| Measured in the final engineering receipt | Result |
| --- | ---: |
| Windows supervised fixture worker, including process startup | 4.734 s |
| Pool enumeration and independent comparison | 3.96345 s |
| Dummy packet loop, log write and continuity check, 394 packets | 0.00822 s |
| One scalar zero-case summary, excluding bootstrap | 0.00098 s |
| Sampled worker peak working set | 33,787,904 bytes |
| Worker job peak commit | 20,144,128 bytes |
| Dummy JSON packet log | 14,056 bytes |
| Full pytest process, separately timed by pytest | 7.49 s |

Those are fixture measurements. The worker and test timings overlap in functionality and have different process boundaries. They do not measure actual speech, loaded weights, decoder latency or peak synthesis memory.

The maximum research audio is 480 × 7.88 = 3,782.4 s. At each assigned phase the control maximum is 5.72 s plus phase, repeated twice. This adds 46.72 s. Total ≤3,829.12 s, or 191,456 packets and 122,531,840 bytes of composite PCM16. The simpler 6 s per control allowance also fits. There is no rerun allowance.

A conservative planning reservation is 1,500 s for all preflight activity, including checks and retries. This is a planning debit, not a continuously monitored wall-time measurement. Carry it forward within the same 7,200 s ceiling, including the engineering worker reservation. The following is one feasibility scenario for the remaining 5,700 s. No stage has earned this allocation empirically.

| Future stage | Proposed maximum in seconds |
| --- | ---: |
| Dependency validation, setup and model initialization | 600 |
| Synthesis, phoneme capture, resampling and assembly | 900 |
| Independent PCM validation, manifests and hashing | 300 |
| Packet service and logging, both partitions | 3,300 |
| Parsing, bootstrap, sensitivity checks and report writes | 600 |

This scenario requires effective decoding and logging at ≤0.862 seconds per audio second at maximum duration. Reconcile elapsed time and precharge actual jobs in one cumulative ledger before use. Include failures, startup and any installation costs. Never reset the budget for the panel. If an outstanding charge cannot be reconstructed, use a conservative upper bound or stop.

A provisional storage envelope allocates 800 MB to downloads, environment and installation scratch, 200 MB to segment sources and composites, 500 MB to packet and timing receipts, 300 MB to analysis and receipts and 200 MB to contingency, all decimal. Each observation reserves 1,000,000 bytes plus a ledger block. A 750,000-byte packet ceiling leaves timing space. The 488 such reservations including 4,096-byte ledger charges total 489,998,848 bytes. PCM size is bounded. Expanded dependencies, nonstudy materials, native temporary files, bootstrap scratch and actual output growth remain unmeasured.

**Resource enforcement limitation.** Windows denied the requested Job Object working-set limit with error 1314. No privilege was elevated. The implemented job uses kill-on-close, two active processes maximum, a job commit limit, a wall watchdog and working-set polling at approximately 25 ms. Windows reported a page-aligned 3,999,997,952-byte job cap. A separate negative test under a 128 MB cap rejected a 200 MB allocation with MemoryError. A sleeping worker was terminated. A refused allocation can appear in peak commitment accounting. Commit and working set have different meanings. Polling can miss short peaks. Application writes are quota-checked before publication. Native writers and installer scratch are outside that guarantee. Until the native tree and disk containment can be demonstrated, the hard resource qualification is **open**.

## 6. Remaining blockers, in order

1. **Supply and verify the pinned native stack.** The clean inputs and isolated environment lack the required files. No alternative version, old project environment or inferred permission is acceptable.
2. **Demonstrate actual stimulus quality.** On separately authorized disjoint material, verify native output format, executable and dictionary provenance, independent phoneme acceptance, resampling, guard lengths and fixed-slot fit. Check homophone equivalence and token representability before any control inference. No unverified pronunciation change has been adopted.
3. **Qualify runtime isolation and measurement.** Confirm actual loaded CPU provider, thread settings, state resets, observable decode steps, real cadence, log bounds and PCG64 bootstrap path. The code has fixture evidence only. No supported operating rate can yet be claimed.
4. **Prove cumulative resource compliance.** Verify resident-memory and disk containment for every native child, review cumulative reservations and demonstrate sufficient headroom for all stages. Abort if the required limits cannot be enforced. No budget increase is proposed.
5. **Respect the decision boundary.** No freeze has occurred. Before any future authorized execution, review exact code and input receipts, the independent exclusion policy, remaining budget and separate control authorization. A control failure ends the investigation for this design. A pass alone cannot authorize the research cohort.

**Verdict: Hold.** There is enough evidence to retain the design as a proposal. There is insufficient evidence to qualify execution. No conclusions about arithmetic correction, generic context sensitivity or human speech follow from these checks.

## 7. Reproduction and receipts

The full suite uses only temporary fixtures and the locked setup environment. The preflight worker additionally inspects a supplied local uv cache. Choose a new empty receipt destination. Existing receipts are immutable. These commands do not acquire a model or start an experiment.

```powershell
rtk proxy uv run --locked --offline fidelity-check
rtk proxy uv run --locked --offline pytest -q
rtk proxy uv run --locked --offline python -m numerical_asr_fidelity.preflight --cache <UV_CACHE> --receipt <DATA_ROOT>/preflight/engineering-03
```

The final worker used the same command with destination `engineering-02`. The final pytest invocation added `--junitxml=<DATA_ROOT>/preflight/engineering-02/tests.xml`. The earlier `engineering-01` receipt remains separate. The local layout and preserved feasibility memo SHA-256 check passed. The external study inputs, artifacts and runs directories remained empty. The [engineering receipt index](ENGINEERING_RECEIPTS.md) records the exact tested files and checks. No external distribution is intended.
