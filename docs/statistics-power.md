# What an experiment can show

How large a change a paired A/B can detect at the team's scale, and why every comparison is paired by task.

## What flightdeck can tell you

At the team's scale, about 500 trials a month, an A/B of a harness change can show:

### An outcome change of about 15 points or more

For example, a change that moves the share of tasks resolved from 40% to 55%. With 50 tasks run 3 times in each arm
(300 trials), a 15-point change is detected about 4 times in 5. A 10-point change is detected about half the time, a
5-point change about 1 time in 5.

With 30 tasks the smallest change seen 4 times in 5 is about 20 points; with 20 tasks, about 25.

### "Not worse" only with many tasks

The 95% interval on resolved is about 19 points wide at 50 tasks × 3 trials, 24 at 30 tasks and 29 at 20. For a
non-inferiority verdict at a 5-point margin, the whole interval has to sit above −5 points.

When nothing really changed, that happens about 1 time in 5 at 50 tasks: 19% of 20,000 simulated experiments, 16%
non-inferior and 3% better. The other 4 times the report says No decision. At that size it is the honest answer,
not a failure.

Seeing 5-point changes, or a 5-point margin, takes about 400 tasks × 3 trials per arm. That is 2,400 trials, about
five months at this scale, for an interval about 7 points wide.

### Smaller changes in process metrics

Tool calls, cost and wall time are numbers on every trial rather than a pass or a fail. Each comes with its own paired
interval, which is often far narrower than the outcome's.

### Behavior

Whether each behavior spec holds, as a pass rate per variant, and a jump in a spec's nightly violation rate
([behavior specs](behavior-specs.md)).

### What it can't show

An outcome change of a few points, at this budget. Those are judged by process metrics, behavior specs and, later,
trace-mined skill micro-evals.

### Where the numbers come from

flightdeck's own code, on one model of tasks. Each task's base rate is drawn from Beta(1.2, 1.2), with 3 trials per
task and arm, and no real change for the interval widths.

`simulate_power` gives detection at 80% power: a one-sided z test at α = 0.025. Its bar is a 95% interval
above zero. `paired_bootstrap` with the report's verdict rule gives the intervals.

Every `stats compare` prints the smallest change its own experiment can detect.

## Pair by task

At about 500 trials a month, an outcome A/B is only worth running **paired by task**. Every task runs in both arms,
and the comparison resamples tasks. Tasks differ far more from each other than trials of one task do. So unpaired
comparisons, or trial-level resampling, mostly measure which tasks each arm happened to get.

<figure class="af-figure af-figure--scroll" markdown>
--8<-- "docs/assets/paired-by-task.svg"
<figcaption>Every task runs in both arms; the discordant tasks carry the signal</figcaption>
</figure>

A simulation (`stats.core.simulate_power`; task base rates from Beta(1.2, 1.2), one-sided z test at α = 0.025),
50 tasks × 3 trials per arm:

| Lift | Paired power | Unpaired power |
| --- | --- | --- |
| 10 pp | 0.54 | 0.17 |
| 15 pp | 0.83 | |

So the minimum detectable effect at this scale is about **15 percentage points**. Smaller real effects exist; this
budget can't see them. `tests/test_stats.py::test_power_reproduces_the_r1_table` keeps these numbers honest.

## Next

<div class="af-next" markdown>
- [Statistics](statistics.md) `flightdeck stats compare`, which prints what its own experiment can detect.
- [Reports](reports.md#pre-registration) Choosing a margin with these numbers in mind.
- [Functions](statistics-functions.md) `simulate_power`'s neighbours: Wilson, pass@k, the bootstraps.
- [Running experiments](runners.md) How many tasks and trials a plan has, and what that costs.
</div>
