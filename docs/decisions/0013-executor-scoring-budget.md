# 0013: Raise the line limit to 3,920 so the executor is scored without a data plane

Status: Proposed (needs the owner's choice) · Dec 7, 2026 · KAN-671

## Context

[ADR 0012](0012-trial-judgments-budget.md) set `LIMIT` to 3,900 and said features pay with a cut. Main stands at
3,899.

KAN-671 adds one label dimension, the executor (`script`, `template` or `agent`). trace-compiler applies it with
rules; flightdeck holds its gold set ([Label gold sets](../label-gold-sets.md#executor)). `step_labels` has no executor,
so `flightdeck metrics labels` also reads trace-compiler's steps file (`--steps`). Loop 1 can then score labels before
any hangar data plane exists.

The change takes 21 counted lines in `metrics/labels.py`: 3,920, 20 over the limit. Most is the steps query, the
`--steps` option and the executor's lines in the output. The scoring itself is shared with the label scores.

## Options

| Option | What it is | For | Against |
| --- | --- | --- | --- |
| A. Cut 20 lines | Find savings in shipped code elsewhere | The limit holds | A refactor of reviewed code to pay for a small feature; none was found in `metrics/` |
| B. Raise the limit to 3,920 | The measured size, nothing banked | Loop 1 can score labels and executors now | Another raise, against ADR 0012's rule 3 |
| C. Drop `--steps` | Executor in gold files only | About 8 lines | Nothing predicts an executor in flightdeck, so it could never be scored |

## Decision

B is proposed; the owner chooses.

1. `LIMIT` in `scripts/loc_budget.py` is 3,920, with no bank.
2. Measured with KAN-671: 3,920 counted lines.
3. The next growth pays with a cut, as ADR 0012 says.

## Consequences

- Gold sets carry an optional `executor`, and old gold files score as before.
- `--steps` is the path ADR 0010's planned cut needs. Once trace-compiler is the labeller of record, gold sets score
  its steps file, and the SQL labeller can go (KAN-269).
- If the owner picks A or C instead, this record changes before merge.

<div class="af-next" markdown>
- [Decisions](index.md) Every record, by theme.
- [0012: The trial judgments budget](0012-trial-judgments-budget.md) The raise before this one.
</div>
