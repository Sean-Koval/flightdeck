# Data plane tables

The tables of `flightdeck.parquet/v1`: the grain of each, where its rows come from, and which columns can be null.

| Table | Grain | From | Notes |
| --- | --- | --- | --- |
| `runs` | one turn (`run_id` = `hangar.run.id`) or one trial (`run_id` = `<experiment>/<task>/<variant>/<n>`) | trace `turn` span + its job's events; experiment `trials[]` | `verify_passed` from the job's `verify` event (`phase = after_turn`) or the trial's `verify.passed`; `diff_files` from `hangar.diff.files`, since shell writes aren't `file.change` events; `merged`/`merged_by` from `pr.merge`; `truncated` from `hangar.export.truncated` |
| `spans` | one OTLP span | trace | Columns for the taxonomy (`kind` = `hangar.kind`, `tool_kind`, `shell_ops`, `seq`, `seq_end`, `file_repo_path`, `mcp_*`, `approval_*`); everything else in `attrs` JSON. Job/session root spans take the job or session id as `run_id` |
| `events` | one span event, except test results | trace | `steer`/`interrupt` events carry `seq` and, in `attrs`, `hangar.steer.class`; ones recorded before hangar added them have no seq, so their order is by time only |
| `manifests` | one `hangar.manifest/v1`, deduplicated by `digest` | manifest | `skills_effective` as `name@digest`; `json` keeps the whole manifest |
| `grades` | one grader result for a trial | experiment `trials[].grade` | `data` is the JSON the grader wrote to `$HANGAR_GRADE_OUT` |
| `test_cases` | one `test.run` (its `case_name` is null) or one `test.case` | trace `test.run`/`test.case` events; outbox `tests.json` | `trusted` is false for the agent's own in-turn runs; specs that need proof of testing use `trusted and total > 0` |
| `job_events` | one `hangar.job_event/v1` (`run_id` = job id) | outbox `v1/jobs/{date}/{job_id}/events/` | `kind` (`pr.open`, `review.first`, `pr.merge`, `pr.close`, `abandon`, ...); `reason`, `by` and `green_to_merge_seconds` lifted from `data`, which keeps the rest |
| `prs` | one closed GitHub pull request on the team's repos (`run_id` null, `source` = `github`) | GitHub REST, `flightdeck ingest github` | `reverts` is the number of the PR it reverts; for [agent share and reverts](metrics.md#where-the-data-comes-from) |

## What the outbox adds

From the outbox, `runs` also carries `run.json`'s `outcome_class`, `infra_reason`, `job_source`, `job_turn`,
`job_state`, `steers` (`steers.n`) and `questions`. Two flags come with them: `untrusted` (the job's task text came
from outside the trusted list) and `tainted` (the turn read untrusted content). Promotion evidence leaves out runs
with either flag set.

Tapes stay objects under hangar's `v1/tapes/`; they are not compacted.

## What flightdeck writes itself

On collecting its trials, flightdeck stamps `runs.task_digest`, the task directory's digest ([Tasks](tasks.md#digests)).
It also stamps `runs.variant_digest`: the variant as planned, its hangar overlay and environment. They key the [trial cache](cache.md).

`trial_reuse` is flightdeck's too: one row per trial the cache reused for a run set. `run_id` is the reused trial's,
`experiment_id` the run set's, with `age_days`.

`judge_labels` holds one judge label per run, with the rubric version and digest, the judge model, the rationale's
digest and the rubric's calibration status ([Judges](judges.md)).

`spec_results` holds one row per spec or ADR check and unit (a turn, job or session id in `run_id`). Its columns:
`spec_id`, `spec_source` (`spec` or `adr:<repo>/<adr>`), `scope`, `result` (`pass`, `fail`, `not_applicable`,
`unknown`), `repo`, `harness_digest` and `knowledge_snapshot` ([Behavior specs](behavior-specs.md)).

## Nullable until hangar emits them

`knowledge_snapshot` and `grader_digest` stay null until hangar emits them. Traces fill `harness_digest`,
`environment_digest`, `job_state`, `job_reason` and `cache_write_tokens`; where `run.json` has one too, it wins.

`runs.outcome_class` is `agent`, `infra_error`, `cancelled` or `human`, and null for records from before hangar classified outcomes.
It and `infra_reason` come from the trial, or from the turn span's `hangar.outcome.class` and
`hangar.outcome.infra_reason`. `excluded` and `attempt` come from the trial.

## Next

<div class="af-next" markdown>
- [Data plane](data-plane.md) The layout, decoding and querying of these tables.
- [Contracts](contracts.md#flightdeckparquetv1-columns) Every column, generated from the code.
- [Ingest](ingest.md) Filling them on demand.
- [The compactor](compactor.md) Filling them every night.
</div>
