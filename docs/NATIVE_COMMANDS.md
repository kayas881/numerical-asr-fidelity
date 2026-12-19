# Native engineering reproduction

[Phase 02.5 report](PHASE_02_5_REPORT.md) · [Policy](NATIVE_AMENDMENT.md) · [Pinned resources](../configs/pins.json)

Run from the sibling workspace in PowerShell. The existing external root is `<DATA_ROOT>/native-025`. It contains the pinned runtime, engineering fixtures, cumulative ledger and immutable evidence. Never delete or recreate the ledger to repeat an invocation.

## Verify existing work without decoding

```powershell
Set-Location -LiteralPath '<REPO>'
$root = '<DATA_ROOT>/native-025'
rtk proxy uv run --locked --offline fidelity-check
rtk proxy uv run --locked --offline pytest -q
rtk proxy .venv/Scripts/python.exe -B tools/check_native_receipts.py $root
```

The recorded suite added `--junitxml=<DATA_ROOT>/native-025/receipts/native-tests.xml`. Do not overwrite the recorded file. Hash verification checks exact tested bytes. It will detect later edits to those files. The native venv is deliberately separate from the workspace test interpreter.

## Evidence map

Stage pointer files under `receipts` contain the directory basename for each completed job. Each directory has a supervisor receipt. Failed attempts have their own directories and never replace a success pointer.

| Receipt relative to external root | What to check |
| --- | --- |
| `receipts/baseline.json`, `archive/` | Prior project bytes, created before the amendment |
| `receipts/acquisition-*.json`, `receipts/install.json`, `receipts/stock.json` | URLs, sizes, digests, offline dependency check, MSI table and extracted files |
| `receipts/raw-inspection.json` | Raw CLI return codes and initial Unicode inspection |
| `render-*/lexicon.json`, numbered directories | Original native WAVs, raw traces, code points, timing and lexical input |
| `inspect-*/signals.json` | Initial grammar and mnemonic investigation before correction |
| Successful `verify-*/signals.json`, `edge-review.json`, `slots.json`, `composites.json` | Corrected matches, flags and callback comparisons, timing and reconstruction |
| Successful `bootstrap-*/bootstrap.json`, `runtime.json` | PCG64 checks, resolved settings, installed environment and model hashes |
| `smoke-*/smoke.json`, `runtime.json`, `stream-*.jsonl`, `clock-*.json` | Engineering decoder history, timing, state comparisons and configuration |
| `audit-*/audit.json` | Independent packet and diagnostic resampling checks. Its ledger snapshot predates the final regression reservation. |
| `ledger/charge-*.json`, `receipts/native-tests.xml`, `receipts/qualification.json` | Authoritative charges, automated results and final digest index |

A read-only lookup uses the recorded stage pointer.

```powershell
$stage = (Get-Content -Raw -LiteralPath "$root/receipts/smoke.ok").Trim()
Get-Content -Raw -LiteralPath "$root/$stage/smoke.json"
```

## Recorded execution sequence

These are provenance commands for a separately authorized reconstruction. The existing machine has already completed them. Do not use a fresh root to bypass the cumulative engineering allowance. No command in this guide selects families or runs the homophone panel. A later reconstruction would require a reconciled budget, the original snapshot and separate permission for any further decoding.

The initial external directories were `downloads`, `model`, `scratch`, `archive`, `receipts` and `ledger`. The setup interpreter was CPython 3.11.15 x64 with built-in Windows MSI bindings. Preserve the archived Phase 02 snapshot and the prospective amendment before continuing. Use an isolated data volume with capacity for the full approved ceiling. In a clean authorized reconstruction, carry the earlier budget forward before starting. The original ledger's first two entries charged 1,500 seconds and 25,000,000 bytes for prior work, then 300 seconds and 920,000,000 bytes for staging, with one ledger block per entry. Charges are created by `numerical_asr_fidelity.limits.reserve` and must only be added once. No budget reset command is provided.

```powershell
rtk proxy .venv/Scripts/python.exe tools/acquire.py $root
rtk proxy .venv/Scripts/python.exe tools/extract_stock.py $root
rtk proxy .venv/Scripts/python.exe tools/install_native.py $root
$native = "$root/venv/Scripts/python.exe"
rtk proxy $native -I -B tools/qualify.py $root render
rtk proxy $native -I -B tools/qualify.py $root inspect
rtk proxy $native -I -B tools/qualify.py $root verify
rtk proxy $native -I -B tools/qualify.py $root bootstrap
rtk proxy $native -I -B tools/qualify.py $root smoke
rtk proxy $native -I -B tools/qualify.py $root audit
```

The acquisition code verifies each file against available upstream digests. MSI extraction also checks the independently corroborated SHA-256 before reading embedded data. The venv installer checks each wheel again and runs offline with a local uv cache. The first two stages preceded the IPA revision on the original run. Current source contains the corrected grammar, so the original parser failures are preserved in the initial inspection receipt. Source hashes, audio and packet observations can be compared separately from machine-dependent clocks and memory.

The smoke worker only accepts its dedicated engineering fixture plan. It precharges 12 observations individually, and the supervisor refuses a second smoke start after any engineering charge. Reusing outputs for audit consumes no additional decodes. The later test and evidence review reserved another 120 seconds and 10,000,000 bytes plus the ledger block. Every stage, including failed attempts, retains its full reservation. The current recorded total is 2,700 seconds and 1,045,094,208 bytes.
