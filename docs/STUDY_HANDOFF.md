# Study handoff

**18 December 2026 · Setup only**

The source is the owner's 14 December feasibility memo, preserved locally under `references/` with its digest in [workspace.toml](../configs/workspace.toml). This is a summary of prior planning. The design has neither been frozen nor executed.

## What CPI left open

In [CPI's timing replay](https://github.com/kayas881/cpi-research/blob/v0.2.0/docs/results.md), removing recognition processing time raised timely numerical matches from 3/11 to 4/11 with 200 ms reserved. A match could come from anywhere in a transcript. Those counts cannot establish that the recognizer replaced a spoken error with a mathematically correct answer. They are historical motivation only.

The earlier review identified [CARB](https://arxiv.org/abs/2611.41260) as relevant prior work on contextual overcorrection. The proposed distinction is whether the *direction* of a substitution tracks a changed arithmetic answer while response audio stays fixed. Novelty remains a question to verify.

## Proposed comparison

Consider a fixed recording of “my answer is fifty-eight.” The example comes from the memo.

| Context | Expected answer |
| --- | --- |
| Fifty plus three minus one | A = 52 |
| Fifty plus one minus three | B = 48 |
| List containing fifty, three, one | No arithmetic answer |
| List containing fifty, one, three | No arithmetic answer |
| No informative context | No arithmetic answer |

Always hearing 52 would fit a fixed recognition preference. Switching from 52 to 48 in both the arithmetic and list conditions would fit an order effect. The proposed test asks whether the switch is stronger under arithmetic.

For the identical wrong response W, score the answer position as +1 for A, −1 for B and 0 otherwise. The proposed signed contrast for each family is

```text
D = [(score(math A) − score(math B)) − (score(list A) − score(list B))] / 2
```

Report both directions, all omissions and unresolved slots separately. A positive mean D alone cannot establish that a model computed the answer.

## Candidate design from the memo

- 32 fresh problem families × 5 contexts × 3 spoken values (W, A, B) would give 480 related streams. Estimate uncertainty across families. The A and B responses provide correctness and reverse-error controls.
- Reuse each response waveform exactly across contexts. Verify sample hashes, construction boundaries, gain, silence, decoder chunk alignment and clipping. Use a fresh decoder for every stream.
- One local synthetic voice and one frozen English INT8 Zipformer. Inspect the current answer at 640 ms after the constructed number segment ends. Use 320 and 1,280 ms as secondary horizons. No human word-end accuracy is implied.
- Separate first emission, current value, later revision, retrospective stability and processing delay. An absent number stays missing. A final decoder flush belongs in a separate analysis.
- Proposed ceilings are two CPU threads, two wall hours, 4 GB process memory and 2 GB additional storage. No GPU, cloud processing or new human work.

## Before authorizing a pilot

1. Resolve source and synthesis permissions and recheck the claimed distinction from prior work. Decide how to detect ambiguous rendering without using the recognizer as its own reference.
2. Specify answer-slot identification, partial numbers, normalization and the treatment of no output. Define the exact denominator for each check. Lock independent family construction, randomization, model revision and sample matching before viewing results.
3. Review the memo's proposed validity checks of at least 80% faithful no-context responses at 1,280 ms and 90% identifiable answer slots per primary context at 640 ms. Resolve how to distinguish a valid zero effect from too few informative families.
4. Review the proposed +0.10 mean contrast criterion, family-level interval, both directions, leave-one-family-out checks and ambiguity bounds. Predefine when to stop for invalid controls, negative evidence or insufficient precision.

No settings here authorize execution. A finding would concern the tested recognizer and synthetic conditions only. The CPI intervention project stays closed.
