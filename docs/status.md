# What's shipped

What runs today, what was merged but never run for real, and the page that explains each.

**Parked 2026-12: frozen at v1.0.0-rc.1; see [KAN-740](https://seanmkoval.atlassian.net/browse/KAN-740).** No new work is planned, and the roadmap is
retired. The path from ingest to a report on the pull request is shipped. Five merged features never had a first
real run, and none is scheduled: nightly checks, sealed holdouts, knowledge evals, the trial cache and mutation
scoring.

## Shipped

Each of these runs today.

<div class="af-table--stack" markdown>

| Feature | What it does | Docs |
| --- | --- | --- |
| **Ingest** | hangar REST or `hangar experiment export` into the Parquet data plane, idempotent; `flightdeck query` over it | [Data plane](data-plane.md) |
| **Compactor** | hangar's GCS outbox into the data plane, nightly on Cloud Run. It needs hangar's outbox on (`HANGAR_OUTBOX_URL`) | [Data plane](data-plane.md#compactor) |
| **Paired statistics** | Task bootstrap, Wilson, pass@k and pass^k, $ per resolved task, a power estimate; exclusions always printed | [Statistics](statistics.md) |
| **Behavior specs** | YAML predicates over traces that count only trusted test runs | [Behavior specs](behavior-specs.md) |
| **Reports** | The pre-registered verdict, pins, outcome, process, cost and spec pass rates, as one PR comment | [Reports](reports.md) |
| **Experiments** | Suites of Harbor-compatible tasks submitted to hangar with concrete model pins and a cost gate; a local Docker backend for fixtures and CI. `harness_lock` variants are not supported yet | [Running experiments](runners.md), [Tasks](tasks.md) |
| **Weekly metrics** | The team's weekly scorecard, one SQL definition over Parquet, as JSON for hangar's digest | [Weekly metrics](metrics.md) |
| **Judges** | Rubric judges used only once calibrated against people (κ ≥ 0.6); estimates by prediction-powered inference | [Judges](judges.md) |

</div>

## Merged, never run for real

The code for each of these is in. None has run for real; Next is what a restart would do first.

<div class="af-table--stack" markdown>

| Feature | What it does | Next | Docs |
| --- | --- | --- | --- |
| **Nightly checks** | `check run` over a day of the data plane, ADR `checks:`, change-point alerts | Schedule it, with a real team ADR | [ADR checks](adr-checks.md) |
| **Sealed holdouts** | Hash-manifested, canaried task sets written blind and scored once | Seal the first set | [Holdouts](holdouts.md) |
| **Knowledge evals** | A 40-question gold set scored on correctness and citation validity | Write and score the gold set | [Knowledge evals](knowledge-evals.md) |
| **Trial cache** | Reuse trials whose inputs haven't changed; a nightly drift sentinel | Run the sentinel nightly | [The trial cache](cache.md) |
| **Mutation scoring** | Remove one harness component at a time and check that a grader or spec notices | Run it live for the first time | [Mutation scoring](mutation-scoring.md) |

</div>

## Small by design

flightdeck's analysis code is capped at 3,920 counted lines, enforced in CI. It is full, so the next growth
needs a cut ([ADR-0013](decisions/0013-executor-scoring-budget.md)).

Every command and flag is in the [CLI reference](cli.md). What flightdeck reads, writes and pins is in
[Contracts](contracts.md).

## Next

<div class="af-next" markdown>
- [Getting started](getting-started.md) The shipped path, in six commands on the fixture.
- [Concepts](concepts.md) The vocabulary these features use.
- [Decisions](decisions/index.md) Why flightdeck is this small, and where its boundary is.
</div>
