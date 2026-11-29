# Ingest

How does one experiment get into the data plane now, without waiting for the night? `flightdeck ingest` pulls
it from hangar, or reads an export.

It covers the wait for the night's [compaction](compactor.md), and a hangar whose outbox is off. Code:
`src/flightdeck/dataplane/ingest.py`.

```sh
flightdeck ingest export DIR                                  # files from `hangar experiment export <id> -o DIR`
flightdeck ingest experiment <id> --hangar URL                # REST; bearer token from HANGAR_TOKEN
flightdeck ingest job <id> --hangar URL                       # GET /api/jobs/{id}/trace + /manifest?turn=N
flightdeck ingest session <name> [--turn N] --hangar URL      # GET /api/sessions/{name}/trace + /manifest?turn=N
flightdeck ingest file TRACE.json [--manifest M.json]         # a saved trace: the same rows, no hangar or token
```

All write to `--out` (default `~/.flightdeck/data`, or `FLIGHTDECK_DATA_URI`), with `source` = `experiment`, `job` or
`session`.

## REST and export are one path

REST ingest streams the index and each trial's `links.manifest` and `links.trace` to `<out>/raw/<id>/`, in
`hangar experiment export`'s layout (`index.json`, `trials/<task>__<variant>__<n>[~<attempt>]/*.json`). Then it reads
that directory like an export. Both produce identical tables, and nothing large is held in memory.

## Experiments

One `runs` row per trial, from the index. A trial's spans, events and test results take the trial's `run_id`
(`<experiment>/<task>/<variant>/<n>`), and its run row is `truncated` when its trace was.

A trial hangar retried after an infrastructure error keeps its row, `excluded`. The retry is a second
row under the same `trial_key`, with `run_id` `<experiment>/<task>/<variant>/<n>~<attempt>`.

Pins that break hangar's model rule are warned about, as `experiment status` reports them. A trial still pending or
running has `outcome` null, and statistics leave it out.

Drifted trials (`trials[].drift`) are kept, with `drift` set; `flightdeck stats compare` excludes them unless
`--include-drift`. hangar's anti-forgery fields land in `runs.task_invalid`, `runs.contaminated` and
`runs.grade_trust`.

## Idempotent

Each unit (an experiment, a job, a session) owns one Parquet part per table and day, `part-<unit>.parquet`.
Re-ingesting replaces the unit's rows by `run_id`, so it adds no duplicates. A trial that finished on a later day
moves partitions instead of staying behind.

A session's unit is `session-<hangar.session.id>`, read from its trace, so `ingest session <name>` and `ingest file`
share one part. Before, `ingest session` named the part for the ref it was given. Re-ingesting moves those rows out
of the old `part-session-<name>` parts, its session's name or that ref, and other runs there stay.

A job's main session ingested as a session holds the job's runs: the same `hangar.run.id`. Each run is stored once,
the job's copy, in either order. Ingesting the job takes its runs out of every session part. Ingesting the
session skips the runs a job part already holds.

The job's copy wins because its rows are richer: its state, verify result, PR and after-turn checks. Re-ingest the
job to refresh a turn it caught while running. Experiment and local run-set parts are left alone.

An experiment owns its trials' jobs, so a trial is stored once, the experiment's copy with its grade and trial key.
Ingesting a job the data plane holds as a trial, or a session of that job, writes nothing and says so on stderr.
Ingesting the experiment takes those jobs' and sessions' rows out of their parts.

The [compactor](compactor.md#ingests-copies)'s `part-0` outranks job and session parts. Ingesting a job or session
skips the runs `part-0` already holds, read from the outbox's `run.json`, and writes the rest. A compaction takes
its runs out of job and session parts, so either order stores a run once.

A trial's turn is the exception: the experiment's rows win, for their judgments. Ingesting the
experiment takes its trials' jobs' rows out of `part-0`, but not manifests, a truncated trace's spans and events,
or test runs it lacks.

Test runs follow the same rule by `test_run_id`. A job's after-turn check is filed under the job id, and the outbox's
`tests.json` has it too. Ingesting a job or session skips the test runs `part-0` holds; a row without a `test_run_id`
is kept.

## Validation

The index and manifests are checked against hangar's `experiment.schema.json` and `manifest.schema.json`. Those are
vendored in `src/flightdeck/dataplane/hangar_schemas/` with the hangar commit they came from (`SOURCE.json`);
`python scripts/sync_hangar_schemas.py --hangar ../hangar` refreshes them.

A mismatch warns and the ingest continues. The flatteners keep what they understand, and the raw JSON stays in the
export or `raw/` directory.

## Tokens

hangar scopes every record to its owner (spec 0014 §1). A member token sees its own experiments, jobs and sessions;
an admin token sees everyone's; a `jobs` token sees what it submitted. A 404 means missing *or not yours*, and is
reported that way.

A report on your own experiment needs only your member token. A team-wide report needs an admin token, kept in the
operator's environment.

## Next

<div class="af-next" markdown>
- [Data plane](data-plane.md) The tables these rows land in.
- [The compactor](compactor.md) The nightly path from hangar's outbox.
- [Statistics](statistics.md) What reads the trials once they are in.
</div>
