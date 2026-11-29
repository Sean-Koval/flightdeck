# 0012: Raise the line limit to 3,900 so a trial's judgments survive the dedupe

Status: Accepted (owner-chosen 2026-11-29) · Nov 29, 2026 · KAN-636

## Context

[ADR 0010](0010-default-specs-budget.md) set `LIMIT` to 3,875 and said the next growth would pay with a cut.

The data-plane dedupe work (KAN-632 to KAN-637) then spent the remaining budget on correctness. Each run, job,
session and test run is now stored once. Main stands at 3,875, the limit exactly.

KAN-636 closes the last overlap. A trial compacted from the outbox and ingested as an experiment counted twice in
`runs` and `grades`. The owner chose the experiment's copy, since only it carries contamination, drift, exclusion,
task validity and trust. With the compactor's copy, `stats compare` and the trial cache would see such trials as clean.

The fix takes 15 counted lines: 3,890, 15 over the limit. Half is in the compactor, which leaves those rows out, and
half in ingest, which takes them out of `part-0`. Either order must count the trial once, so both halves are needed.

## Options

| Option | What it is | For | Against |
| --- | --- | --- | --- |
| A. Cut 15 lines | Find savings across `dataplane/`, `specs/` and `metrics/` | The limit holds | A refactor of shipped code to pay for a correctness fix |
| B. Raise the limit a little | `LIMIT` to 3,900: the fix plus 10 lines | Judgments survive now; the next small fix fits | A third raise this month, against ADR 0010's rule 3 |

## Decision

B, the owner's choice.

1. `LIMIT` in `scripts/loc_budget.py` is 3,900.
2. Measured with KAN-636: 3,890 counted lines, so 10 lines are banked.
3. The bank is for a small correctness fix, such as a remaining data-plane overlap. Features pay with a cut.

## Consequences

- KAN-636 lands as written, and contaminated or drifted trials stay excluded.
- ADR 0010's planned cut still stands: the SQL labeller's lines go once trace compiler is the labeller of record
  (KAN-269, KAN-208).
- Revisit if the bank runs out before that cut lands.

<div class="af-next" markdown>
- [Decisions](index.md) Every record, by theme.
- [0011: The first decision (plugin A/B)](0011-first-decision-plugin-ab.md) The record on the first decision.
</div>
