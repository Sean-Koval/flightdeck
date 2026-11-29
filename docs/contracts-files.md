# Files a team commits

The files flightdeck reads from a team's repositories: which command reads each, its keys and where it lives.

| File | Read by | Keys | Lives in | Docs |
| --- | --- | --- | --- | --- |
| A suite (`suite.yaml`, any name) | `experiment run`, `mutate plan`, `cache sentinel` | `suite`; `tasks` (task directories or directories of them, relative to the file); `variants` (hangar's overlay: `environment`, `harness[@version]`, `model`, `approvals`, `skills`, `skills_remove`, `instructions`, `instructions_append`); `n`, `environment`, `budget_usd`, `trial_budget_usd`, `parallel` | Beside its tasks | [Running experiments](runners.md#commands) |
| `decision.yaml` | `report experiment --decision` | `metric` (`resolved`, `cost_usd`, `tool_calls`, `wall_s`), `direction` (`higher` or `lower`), `margin` (in the metric's units), `min_tasks` (default 10), optional `rubric` | Committed before the first trial finishes | [Reports](reports.md#pre-registration) |
| `budgets.yaml` | `experiment run`'s cost gate (`--budgets`, `FLIGHTDECK_BUDGETS`, else `./budgets.yaml`) | `month_usd`, `authors: {<login>: <usd>}` | The private data repository | [Pins and the cost gate](pins.md#the-cost-gate) |
| `task.toml`, `[flightdeck]` | Every command that loads a task | `tags`, `sealed`, `environment`, `mined_after`, `mined_from`; `[flightdeck.source]` `repo`, `base_sha`, `base_branch`, `issue`, `verify`; `[flightdeck.grader]` `command`, `files_digest` | Each task directory (Harbor's keys stay where Harbor puts them) | [Tasks](tasks.md#layout) |
| A rubric (YAML) | `judge label` / `calibrate` / `score` / `estimate`, and `decision.yaml`'s `rubric` | `id`, `version`, `question`, `scale` (`binary`, or `ordinal` with `levels`), `criteria`, `examples`, `judge: {model, prompt}` (a concrete model id) | The private data repository | [Judges](judges.md#a-rubric-version) |
| An ADR with `checks:` | `check run --adrs` | `checks:` in its front matter with `status: accepted`, or in a fenced `yaml` block under a `Status: Accepted` line; each check is a spec without the header (`id`, `scope`, `applies_when`, `harness`, `assert`) | The team's repositories, `docs/decisions/` | [ADR checks](adr-checks.md) |

## Next

<div class="af-next" markdown>
- [Contracts](contracts.md) What flightdeck writes from these files.
- [Running experiments](runners.md) A suite, planned and submitted.
- [Tasks](tasks.md) The task directory around `task.toml`.
- [Reports](reports.md#pre-registration) What `decision.yaml` decides.
</div>
