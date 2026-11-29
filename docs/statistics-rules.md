# Rules for reports

What every report and comparison counts, what it leaves out, and when a mutant counts as killed.

## Resolved

The grader passing (`grades.exit_code = 0` and `applied`), else hangar's after-turn verify. The report names which one
it used.

## Exclusions

Always listed with counts: `infra_error`, cancelled trials, drift (a trial configured unlike its variant) and
truncated traces (process metrics only). Then tainted runs (promotion only) and unknown cost ($ metrics only).

## Saturated tasks

Listed, since they carry no information: every trial of every arm had the same outcome.

## Seeds

Every resampling takes one, and reports print it.

## Reused trials

Trials from the [trial cache](cache.md) count like new ones and are deduplicated by `run_id`, so a trial never
counts twice in one analysis. The comparison says how many were reused and how old they are.

## Mutation scores

`flightdeck mutate score` ([mutation scoring](mutation-scoring.md)) counts a mutant **killed** when
either:

- **the outcome moved**: the paired task bootstrap of resolved (mutant − base, tasks resampled, seed 0) has a 95%
  interval that excludes 0; or
- **a spec broke**: the spec held on the base, and on the mutant it is below the bound. Holding means its pass^k over
  tasks (k = the fewest judged trials of any task) is at least the bound (default 0.9). Only `pass` and `fail` count;
  `not_applicable` and `unknown` units are left out.

The **mutation score** is killed / (killed + survived) with a 95% Wilson interval. Equivalent mutants (no observable
difference expected) and mutants without trials are reported but not counted.

With n = 2 trials per task, a spec needs every judged trial to pass on the base to reach 0.9 on a small suite. So the
spec criterion is strict on the base and loose on the mutant: one failing task on the mutant is enough to kill it.

Read a survived mutant as "this suite didn't notice", not as "this component is useless".

## Next

<div class="af-next" markdown>
- [Statistics](statistics.md#exclusions) The exclusions `stats compare` applies, in order.
- [Reports](reports.md) Where these rules show: the tables, the exclusions, the pins.
- [Mutation scoring](mutation-scoring.md) Planning and running the mutants.
- [The trial cache](cache.md) Where reused trials come from.
</div>
