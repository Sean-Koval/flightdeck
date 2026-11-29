# Concepts

One vocabulary for flightdeck's code, docs and reports. Where hangar or ai-dlc uses a word differently, the entry
says so.

<figure class="af-figure af-figure--scroll" markdown>
--8<-- "docs/assets/verdict-rule.svg"
<figcaption>The five verdict words, and the interval that picks each one</figcaption>
</figure>

## The verdict

The words a report's headline uses.

| Term | Meaning | Source |
| --- | --- | --- |
| **verdict** | A report's one-word judgement of an experiment: "better", "non-inferior", "worse", "No decision" or "No verdict". "No decision": the interval spans the margin, or too few tasks are paired; "No verdict": no valid `decision.yaml`. The report's headline: the candidate arm against the control arm on one metric, with the paired difference and its interval beside it. See [reports.md](reports.md#pre-registration) | flightdeck report |
| **decision.yaml** | The pre-registered rule a verdict follows: `metric`, `direction`, `margin`, `min_tasks`. Committed before the first trial finishes; the commit time, not the file's, is what counts. Written, edited or committed later: No verdict | [reports.md](reports.md#pre-registration) |
| **variant** / **arm** | One configuration under comparison in an experiment (a harness, model, skill set or instruction). Every trial belongs to one. A comparison has two arms | `hangar.experiment/v1` |
| **control** / **candidate** | The two default arms: *control* is what runs today, *candidate* is the change under judgement. The verdict is always *candidate against control* (`--baseline` and `--candidate` rename them); the report names each arm as hangar's experiment described it | `flightdeck stats compare` |
| **margin** | The pre-registered non-inferiority margin, in the metric's units (a proportion for resolved: `-0.05` is 5 points worse). An interval wholly above it is non-inferior; wholly below it is worse | `decision.yaml` |
| **pp** | Percentage points: the difference between two rates. Resolved going from 40% to 55% is +15 pp (not +37%) | reports, `stats compare` |
| **CI** | The 95% confidence interval around a paired difference, from a task bootstrap. A verdict reads the interval, never the point estimate alone: "better" means the whole interval is above zero | [statistics.md](statistics.md) |

## What runs

Runtime, harness, environment, session, turn, job, work item, trial, experiment and pin set are defined in
[What runs](concepts-runs.md#what-runs).

## What grades

Task, suite, holdout, knowledge snapshot, check, grader, spec and judge are defined in
[What grades](concepts-runs.md#what-grades).

## What a trial can be

Outcomes, and the trials a comparison leaves out.

| Term | Meaning | Source |
| --- | --- | --- |
| **resolved** | The grader passed (`exit_code == 0` and `applied`), else hangar's verify after the turn passed. Reports always say which | |
| **infra_error** | A trial that failed for infrastructure reasons, not the agent's. Retried, and excluded from statistics | |
| **drift** | A trial whose configuration differs from its variant's other trials (`trial.drift`) | `hangar.experiment/v1` |
| **tainted** | A run that read untrusted content; excluded from promotion evidence | |
| **saturated task** | A task where every trial of every arm had the same outcome: it carries no information for a comparison | |
| **discordant pair** | A task where the two arms disagree on the outcome | |

## Words we don't use

- "eval run" for a trial; "test" for a grader (a test is one case in a check or a grader).
- "harness" for the runtime alone, in flightdeck's own text: say runtime.

## What's shipped

Each feature's status has its own page: [What's shipped](status.md).

## Next

<div class="af-next" markdown>
- [Getting started](getting-started.md) The words in use, on the fixture experiment.
- [Reports](reports.md#pre-registration) The verdict rule in full.
- [Statistics](statistics.md) pp, CI, margin and the paired bootstrap, with the numbers.
- [Contracts](contracts.md) What each term maps to in hangar's interfaces and the data plane.
</div>
