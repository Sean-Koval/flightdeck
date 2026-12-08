# Label gold sets

How often are the [step labels](process-metrics.md#step-labels) right? A gold set answers it. It is a file of tool
calls that a person labelled by hand. `flightdeck metrics labels` scores the labeller against it.

```sh
flightdeck metrics labels --gold gold.jsonl --data /tmp/plane --min-accuracy 0.85
```

It prints the first-label accuracy, then precision and recall for each label, then every call it got wrong. It exits 1
when accuracy is under `--min-accuracy`, so a nightly job can fail on a regression. When the gold set has
[executors](#executor), the same scores follow for them.

## The file

One JSON object per line, one line per tool call:

```json
{"run_id": "run-1", "seq": 7, "label": "test", "labels": ["test", "edit"], "executor": "script"}
```

<div class="af-table--names" markdown>

| Field | What |
| --- | --- |
| `run_id`, `seq` | The call, as `step_labels` keys it (`seq` is `hangar.seq`) |
| `label` | The call's main label: the first of its labels in the [taxonomy's order](process-metrics.md#step-labels) |
| `labels` | Optional: every label the call should carry. Without it, `[label]` |
| `executor` | Optional: `script`, `template` or `agent` ([Executor](#executor)). Any other value is refused. A call without one isn't scored for it |

</div>

Accuracy compares `label`. Precision and recall compare the label sets, so a call that writes and tests counts for
both `edit` and `test`. A gold call missing from the data plane is counted apart, never as a miss.

## Executor

The executor says what a call needs to run: the same command, a filled-in command, or judgment. It sits beside the
[step labels](process-metrics.md#step-labels): a call has one label and one executor.

<div class="af-table--names" markdown>

| Executor | When | Examples |
| --- | --- | --- |
| `script` | Same inputs, same action, an output a check can read | `pytest -q`, `git status`, `npm run build`, a lint run |
| `template` | A script with values from the ticket or context | `git checkout -b KAN-12-x`, `git commit -m "KAN-12: ..."`, `gh pr create --title ...`, a deploy naming its service |
| `agent` | Needs judgment | Editing source, reading or exploring to decide, writing a plan |

</div>

For a hard call, ask whether a person could write the command before the run starts. With nothing left to choose, it
is `script`. When only the ticket's values change, it is `template`. When the run's own findings decide it, it is
`agent`.

flightdeck owns this definition; trace-compiler's `executor-v1` rules follow it. flightdeck holds the gold set and
scores it. `step_labels` has no executor, so `--data` reports every gold executor as unpredicted; score it with
`--steps`.

## Scoring a steps file

`--steps` reads predictions from a JSON lines file instead of the data plane, so no hangar plane is needed:

```sh
flightdeck metrics labels --gold gold.jsonl --steps steps.jsonl
```

It is trace-compiler's interchange, one object per tool call: `run_id`, `seq`, `tool`, `activity` (the step label) and
`executor`. It also carries `input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_creation_tokens` and
`duration_ms`, any of them null. Other keys are ignored. `activity` is the predicted label, and the call's whole label
set. Give `--data` or `--steps`; with `--steps`, the data plane is not read.

For a Claude Code transcript, `run_id` is the session id and `seq` the call's order from 1, not `hangar.seq`. So a
gold set is keyed for one source or the other. A null `activity` means an activity rule was undetermined. The call
still counts as present, with the label `undetermined`, so it is a miss and its executor is scored.

trace-compiler's activity rules (`hangar-activity-v3`) emit only `reference`, `vcs`, `test`, `edit`, `setup`, `plan`,
`explore`, `verify` and `other`. They never emit `pr`, `ci_wait`, `review` or `tracker`, so a gold call with one of
those always misses under `--steps`.

## Writing one

Label from the call's whole input and its output, not from the trace's clipped preview. Note the reason for a hard
call. Two people labelling the same calls tell you how sharp the taxonomy is before you trust any score.

Real gold sets are team data: they live in the private data repo, beside the plane they score
([ADR-0002](decisions/0002-public-code-private-data.md)). The repo has a synthetic set,
`tests/fixtures/labels/gold_calls.jsonl`. Its author also wrote the rules, so it shows known limits, not real accuracy.
CI fails when the rules score lower on it than before.

Beside it, `gold_executor.jsonl` and `steps.jsonl` are a tiny executor set and its predictions. They test the scoring,
not trace-compiler.

## Next

<div class="af-next" markdown>
- [Process metrics](process-metrics.md#step-labels) The step labels a gold set scores.
- [Judges](judges.md) Calibrating a model's labels against people.
</div>
