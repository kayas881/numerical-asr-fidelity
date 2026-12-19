# Phase 02 engineering receipts

18 December 2026 · Local verification only · [Decision and command record](PHASE_02_REPORT.md)

The final receipt folder is `<DATA_ROOT>/preflight/engineering-02`. The test XML contains local machine metadata and stays private. The 56 passing checks used disjoint fixtures. The job receipt measures the preflight worker only. No study outputs or selection seed are present.

## Receipt digests

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| charge-0000.json | 31 | `3e3f67199bbd63bcc66ed24c527510d14322904e5bf8016d7025ee3d3d997104` |
| fixture.log | 14056 | `83658f5fb9551cb92e199e0e01b2def789f8b037eab2a5500fe180bd72cc04a6` |
| supervisor.json | 125 | `c53bb72ff2318d2b714f418702a7321a5f7916414ef3bd77defc45280569e465` |
| tests.xml | 5573 | `619fb94feeb73ab4575971599c9371d2df0d1a246fd0ee5f4f20ff66f26645f5` |
| validation.json | 15737 | `f4a924274b41fcc1221d1dfab9cc12e600fe544b7484064f7dd7da84f0ac2eb8` |

## Tested source and input pins

The following hashes were recomputed against the worker receipt after the final test run. They identify local bytes. They confer no upstream authenticity.

| Workspace file | SHA-256 |
| --- | --- |
| [configs/pins.json](../configs/pins.json) | `f94509c4de3f039014098a87dacab53351487f6c873864cc4d3d5828883a70e8` |
| [configs/windows-cp311.lock](../configs/windows-cp311.lock) | `5917a0be0b6e151209c160c7166fc2e8f39c7845af5a5d6a5f1d7b03ac2a9265` |
| [src/numerical_asr_fidelity/__init__.py](../src/numerical_asr_fidelity/__init__.py) | `743c467486f50350a3d28a21d7413bacb19f36186958e752eafd273cb6155bf6` |
| [src/numerical_asr_fidelity/analysis.py](../src/numerical_asr_fidelity/analysis.py) | `03de6f7006c84a0343df131c78e695223ebc5c9a135b9a379773a80573dead9d` |
| [src/numerical_asr_fidelity/audio.py](../src/numerical_asr_fidelity/audio.py) | `8e571e34f7e97257ed2bc88b531a9d553161f9f3bd22b033529746c186cc07fa` |
| [src/numerical_asr_fidelity/audit.py](../src/numerical_asr_fidelity/audit.py) | `6e025fdc49da804a70b8cfa06df4dd84daa6d223238e919b0ed73e8ba16705c9` |
| [src/numerical_asr_fidelity/control.py](../src/numerical_asr_fidelity/control.py) | `20a059c512838ccff7ffef1a25f43159e82445e576c419f920764accedf83655` |
| [src/numerical_asr_fidelity/design.py](../src/numerical_asr_fidelity/design.py) | `4bc1b26eb54a4be2d1f4ba41b067cb989350c98635a38ce7801ef02954b00924` |
| [src/numerical_asr_fidelity/limits.py](../src/numerical_asr_fidelity/limits.py) | `5d62eec6df7470e58e10c2912a0cb1e872396b1541a91d181928840fa3eb6b95` |
| [src/numerical_asr_fidelity/pipeline.py](../src/numerical_asr_fidelity/pipeline.py) | `7f85362c5f270a18a5be482cdacd3af93f84ba166361c6589ca9be6ed6e9d039` |
| [src/numerical_asr_fidelity/preflight.py](../src/numerical_asr_fidelity/preflight.py) | `a8184634cf1983c55477e2655a9f6226421564a1cba517b1de5190ec552c4305` |
| [src/numerical_asr_fidelity/resources.py](../src/numerical_asr_fidelity/resources.py) | `c9a3bc816488584f7e58b6e3cdf81fc68a3deb7b7053268a7585b55420029b76` |
| [src/numerical_asr_fidelity/slot.py](../src/numerical_asr_fidelity/slot.py) | `24b867d1fb6c9cd23cfff77ee402c35c0eaccde33179281f04623c04a1287ea0` |
| [src/numerical_asr_fidelity/stream.py](../src/numerical_asr_fidelity/stream.py) | `4ed7ff79da66a31981ccd6559c06ca59d279f49545469993fc04569b87f79952` |
| [src/numerical_asr_fidelity/workspace.py](../src/numerical_asr_fidelity/workspace.py) | `73782673def7befd5ce4a4b82fd99081e90fd974ce5f4fd1bdce8100159c185b` |
| [tests/test_integration.py](../tests/test_integration.py) | `93ae50c1016acbe9a010c9647123a47074beb28853fa103e29a1205f9698fe8c` |
| [tests/test_qualification.py](../tests/test_qualification.py) | `8085cf835c4ba502b7a2efcb617bfad06bed267c5e27d70c399b4565c79dd64a` |
| [tests/test_workspace.py](../tests/test_workspace.py) | `4a2375f5b569b9d4f46269d6c2efe54a9c14270f30e04543e5d55f1369de9d0c` |
| [uv.lock](../uv.lock) | `886b099ee46b9f0361806dfe49e511027beea9236b4e2b8cc749564548d6ca62` |

## Upstream checks

On 18 December the exact model revision metadata and four PyPI release records agreed with the digests in the earlier implementation specification. The eSpeak MSI release asset had no reported digest. The 30 hashed files in two expanded Sherpa packages matched local wheel RECORD entries. The validation receipt includes the native file hashes and the 18 checked API keywords. The DLL version was obtained from Windows VersionInfo independently. No native model load was performed.

The earlier engineering-01 worker run is preserved separately. A first attempt to set a privileged Windows working-set limit failed with error 1314. A missing receipt parent initially stopped an invocation before worker startup. The final worker creates missing parents and refuses an existing destination. The earlier failures are excluded from final worker timings.
