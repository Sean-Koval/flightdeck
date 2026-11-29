# Statistics

How flightdeck turns trials into numbers a team can decide on: paired by task, every interval with its n and seed.
Code: `src/flightdeck/stats/core.py`.

<figure class="af-figure fd-term af-figure--scroll" markdown>
![The output of flightdeck stats compare on the fixture experiment: 10 of 32 resolved for control and 16 of 31 for candidate with Wilson intervals and dollars per resolved task, the paired difference of +21.2 pp with its 95% interval, the minimum detectable lift, and the exclusions](assets/stats-compare.svg){ width=660 }
<figcaption>stats compare on the fixture: each arm's rate, the paired difference, the power line, the exclusions</figcaption>
</figure>

## `flightdeck stats compare`

```sh
flightdeck stats compare <experiment> [--baseline control] [--candidate candidate] [--metric resolved|cost_usd|tool_calls|wall_s]
                         [--include-drift] [--seed 0] [--data DIR]
```

Code: `src/flightdeck/stats/compare.py`.

Per variant it prints the trials and the resolve rate with its Wilson interval (or the metric's mean). Dollars
per resolved task follow, with their task-bootstrap interval. Then the paired difference, candidate minus baseline, with its 95%
task-bootstrap interval and the numbers of tasks and trials.

After that: concordant and discordant tasks (resolved), a power line, the resolved definition used, the exclusions
with counts, and the saturated tasks. The power line is the smallest lift `simulate_power` detects at 80% power with
this many tasks and trials, cached per n.

`tool_calls` counts the trial's `tool.call` spans; `wall_s` is the trial's finish minus start.

### Exclusions

First match wins:

- `not finished`: pending or running.
- `infra_error`: hangar's `outcome_class = infra_error`, or `excluded`. hangar retries it as the next attempt under
  the same key. flightdeck never infers it from a failure reason; a null class is unknown, not infrastructure.
- `cancelled`, or `outcome_class = cancelled`.
- `human`: a person stepped in.
- `task_invalid`: the task failed hangar's base check.
- `contaminated`: the grader's canary was seen.
- `drift`, unless `--include-drift`.
- `truncated trace`: process metrics only.
- `no grade or verify`.
- `unknown <metric>`: for cost, no usage recorded.

## Later

Sequential and adaptive designs (no peeking at fixed-n experiments), CUPED and confidence sequences for shadow
traffic. And mixed-effects models, a random effect per task, as the preferred model once the task bootstrap is in
routine use.

## Moved from this page

| Was here | Now in |
| --- | --- |
| <span id="what-flightdeck-can-tell-you"></span><span id="an-outcome-change-of-about-15-points-or-more"></span><span id="not-worse-only-with-many-tasks"></span><span id="smaller-changes-in-process-metrics"></span><span id="behavior"></span><span id="what-it-cant-show"></span><span id="where-the-numbers-come-from"></span>What flightdeck can tell you | [What an experiment can show](statistics-power.md) |
| <span id="pair-by-task"></span>Pair by task | [What an experiment can show](statistics-power.md#pair-by-task) |
| <span id="functions"></span>Functions | [Statistics functions](statistics-functions.md) |
| <span id="ppi"></span>PPI | [Statistics functions](statistics-functions.md#ppi) |
| <span id="rules-for-reports"></span><span id="resolved"></span><span id="exclusions_1"></span><span id="saturated-tasks"></span><span id="seeds"></span><span id="reused-trials"></span>Rules for reports | [Rules for reports](statistics-rules.md) |
| <span id="mutation-scores"></span>Mutation scores | [Rules for reports](statistics-rules.md#mutation-scores) |

## Next

<div class="af-next" markdown>
- [What an experiment can show](statistics-power.md) The change an A/B can detect at this scale.
- [Reports](reports.md) The verdict rule these numbers feed.
- [Running experiments](runners.md) How many tasks and trials a plan has, and what that costs.
- [Concepts](concepts.md) pp, CI, margin, saturated task, discordant pair.
</div>
