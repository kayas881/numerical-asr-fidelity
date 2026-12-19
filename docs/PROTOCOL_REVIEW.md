# Protocol review · Numerical ASR Fidelity

**18 December 2026 · Phase 01 · Draft for owner review**

## Recommendation

**Proceed only to a separately authorized engineering preflight. Hold the research run.** A tightly controlled test could tell us whether this recognizer follows an unspoken answer more often under arithmetic than under matched operand order. If the purpose is to rule out modest effects or demonstrate human-speech behavior, abandon this pilot. It cannot reliably do either within the budget.

The strongest reason to proceed is the ability to disprove an appealing explanation. If the recognizer changes just as much when the same operands are read in lists, operand order suffices. A positive score produced only by a reversed list response or missing output would also fail the proposed screen. [CARB](https://arxiv.org/pdf/2611.41260) already documents context-related correction. This study earns its cost only by measuring *which* number replaces the spoken one when the correct answer changes, controlling for order and following the actual stream. Priority remains uncertain.

## What changed from the handoff

| Problem in the initial proposal | Proposed correction | Remaining cost or uncertainty |
| --- | --- | --- |
| “Fresh, balanced families” left selection open. | Fix anchors, distance strata, exact draw and order procedures, independent arithmetic checks and no replacements. Keep 32 families, 15 streams each. | The comparison targets designed pools of compound numerals. Pool feasibility and external overlap are unverified. |
| The response could change acoustically with its question. | Cache segments, verify PCM, match all but two operator slots within each order and phase-shift whole families. | Artificial pauses, lexical differences and the unusual list response could alter recognition. |
| A reference script cannot certify how a number sounds. | Check spelling, pronunciation traces, guards, signal levels and byte reconstruction independently of ASR. | Human intelligibility remains unknown. Suspect stimuli stop the study. |
| A number elsewhere in the transcript could earn credit. | Score only a unique marker and whole suffix. Preserve exact words, partial numbers, revisions, omissions and pre-answer outputs. | Deleted or changed markers lose coverage. Keep those cases in the denominator. |
| A poll could be mistaken for new evidence. | Separate decoder updates, packet observations, causal commitment, retrospective stability and service time. | T is a constructed endpoint. No acoustic sufficiency or real-time intervention claim. |
| Ordinary confusion could masquerade as a context response. | Require ≥77/96 faithful silence controls and ≥26/32 faithful W controls at 1,280 ms. Require ≥29/32 located W slots in each spoken arm at 640 ms. | Engineering tolerances only. The added W floor can block analysis even if the pooled floor passes. |
| A quiet system could ignore preceding speech entirely. | Offer four isolated spelling contrasts as a development check. | Eight extra decodes need explicit inclusion. The default remains 480. A successful control does not establish arithmetic sensitivity. |
| Mean D can hide one-sided effects, list reversals or omissions. | Publish the A and B contrasts, math and list terms, direct witnesses in both directions and two levels of unresolved-slot bounds. | Strict corroboration sacrifices sensitivity. The two directions can occur in different families. Only paired switches demonstrate both within a family. |
| A degenerate bootstrap could falsely settle a sparse result. | Keep the paired bootstrap descriptive. Use a conservative bounded-mean interval, worst-case completions and deletion checks for the decision. | The bound is deliberately wide and depends on independent family draws. A zero panel stays inconclusive for the target magnitude. |
| A model release name or open-source engine license could be overinterpreted. | Nominate exact export and package bytes and require local library and resource receipts. Distinguish private execution from conveying output. | Installed identity, compatibility and permissions for any nonstock resources remain unverified. No distribution decision. |

## Decision at the proposed budget

The sole primary endpoint is the W contrast at T + 640 ms. Only 128 of the 480 streams enter its numerator. There are 32 family contrasts. The remaining streams diagnose ordinary fidelity, correct answers and reverse errors. Secondary cutoffs cannot replace the primary.

Four hypothetical +1 families and 28 zeros clear the +0.10 point threshold but do not clear the uncertainty test. Even 32 zeros give an approximate conservative interval of [−0.218, +0.218]. This is a weak design for demonstrating absence. A zero panel would establish exactly zero observed contrast on these items, with no precise population conclusion. Keep the budget because the only justified aim is a large-signal screen. Do not increase the sample in response to the results.

Apply the full [decision order](ANALYSIS_PLAN.md) before interpreting any positive or negative result. Stop on invalid measurement. A corroborated positive result would justify considering independent replication only. A valid upper bound below +0.10 would argue against the target magnitude for this setup. Inconclusive results end the pilot too.

## Unresolved before any research run

1. **Scope.** Review the restricted estimand, conservative decision rules and optional development panel. My preference is to include the panel if eight additional development decodes are allowed. It fits the audio-time ceiling and provides a reason to stop before the main run. Without it, context responsiveness is an open alternative explanation.
2. **Identity and permission.** Establish whether an authorized local copy matches the specific June export. Check the actual Windows runtime and stock English data tree against the [implementation appendix](IMPLEMENTATION_SPEC.md). Verify the dependency lock and disk footprint. Do not substitute a similar installation. Private synthesis is conditional on those checks. Public synthetic redistribution remains unresolved.
3. **Construction.** Verify every assigned pool exists. Check the proposed independent pronunciation grammar against the pinned engine's symbol conventions. Check fixed slots and end guards on unrelated engineering material only if later authorized. Any necessary redesign must precede selection and research decoding. No selecting rows to fit the waveform budget.
4. **Measurement.** Test the parser, audio verifier, readiness logging, fresh decoder state, phase accounting and uncertainty calculations on disjoint fixtures. Confirm feasibility under two CPU threads, 4 GB memory, 2 GB added storage and two cumulative wall hours. No measured runtime is available for this design.
5. **Decision record.** Document separate authorization, finalized specifications and hashes before execution. Stop if prior work already answers the same controlled question, if the checks cannot fit, or if only a generic context comparison remains. No method changes after opening outcomes.

## Evidence and scope of this review

Read the [handoff](STUDY_HANDOFF.md) and its preserved feasibility memo, checked public literature and upstream metadata, and examined the mathematical behavior of the proposed statistic. The reference digest is recorded in [workspace metadata](../configs/workspace.toml). The historical CPI observations motivate a question only. No prior cohort supplies an observation here.

- [Literature and novelty](LITERATURE_REVIEW.md)
- [Experimental protocol](PROTOCOL_DRAFT.md)
- [Threats and optional control](THREAT_MODEL.md)
- [Scoring, uncertainty and decisions](ANALYSIS_PLAN.md)
- [Implementation and permissions](IMPLEMENTATION_SPEC.md)

Workspace verification on 18 December used `rtk proxy uv run --locked --offline fidelity-check` (layout and memo SHA-256 matched) and `rtk proxy uv run --locked --offline pytest -q` (9 passed). The six review documents passed local link-target and Markdown table checks. These checks cover setup and documentation only. The study code, audio checks and decision procedures remain untested.

No approval or freeze is recorded. No research manifest, model acquisition, synthesis, inference, participant work, remote compute or publication occurred. CPI remains closed.
