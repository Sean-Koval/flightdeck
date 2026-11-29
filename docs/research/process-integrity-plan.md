# Plan: preserve process-evidence integrity

This note is the plan for one bounded slice of process-evidence integrity work; it describes no enabled feature.

The slice fixes existing analysis behavior on synthetic traces. It does not implement causal credit or complete its two parent tickets.

## Scope and choices

Use the existing trace flattener, Parquet tables and SQL views. Do not introduce an evaluator service or hide runtime validation in tests.
Keep the source cap and counted total unchanged. Preserve the first decision's gate ([ADR 0011](../decisions/0011-first-decision-plugin-ab.md)) and ADR 0007's proposed status.

1. Reproduce the DuckDB connection failure with a local empty data plane. Initialize UTC after connection creation, without adding counted lines.
2. Establish the complete test-suite baseline, recording Docker skips separately.
3. Add failing integration tests for unknown test outcomes and duplicated or conflicting span evidence. Keep known failures separate from unknown results.
4. Fix the existing SQL views minimally. Retain raw evidence; never infer success or causal reward from a process label.
5. Document later run/task-family split controls and unchanged-incumbent, raw-history and explicit-rule baselines. Do not execute transfer evaluation.
6. Run lint, types, all tests and the unchanged line-budget check. Review the diff independently and prepare a draft PR.

## Review focus

- An unknown tool result must not finish a repair loop or suppress a later known pass.
- Identical copied evidence must not multiply counts. Conflicting evidence must not become a trusted aggregate.
- Run and source boundaries must prevent one run's edit or success completing another run's chain.
- A tool call labelled `test` is not a trusted test outcome. Neither one establishes causal contribution.
- Synthetic integrity results cannot claim generalization, real-trace quality or human gold labels.

## Verification boundaries

No model calls, paid workers, private traces, production deployment or changed permissions. Dependency setup is separate from the offline test matrix.
The EvolveIPI permission check and the parent tickets' combined preflight remain separate work. Passing these tests does not complete either gate.

Tracking: KAN-175 (this slice) and KAN-176, the two parent tickets; KAN-31, the decision gate; KAN-25, the human gold labels.

## Next

<div class="af-next" markdown>
- [What the check establishes](process-integrity.md) The defects reproduced, and the limits.
- [Trace-learning protocol](trace-learning-protocol.md) The later split controls and baselines step 5 documents.
- [Decisions](../decisions/index.md) The records this research feeds.
</div>
