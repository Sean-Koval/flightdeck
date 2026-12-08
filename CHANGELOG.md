# Changelog

What each flightdeck release added, newest first. A release is a `vX.Y.Z` tag on main, made with the suite's release
checklist ([agent-factory: Releasing](https://sean-koval.github.io/agent-factory/releases/)). The version lives in
`pyproject.toml` and `src/flightdeck/__init__.py`, and `flightdeck version` prints it.

## Unreleased

- **Metrics:** `flightdeck metrics labels` scores a call's executor (`script`, `template` or `agent`) when the gold set
  carries one: accuracy, precision and recall per value, and the misses. `--steps` reads predictions from
  trace-compiler's steps file instead of the data plane, which has no executor; old gold files print as before
  ([Label gold sets](https://sean-koval.github.io/flightdeck/label-gold-sets/#executor), KAN-671).
- **Data plane:** a trial both compacted and ingested as an experiment has each span, event and test run once, the
  experiment's, in either order, as KAN-636 did for runs and grades. The experiment's write takes its trials' jobs'
  `spans` and `events` rows out of `part-0`, and the test runs its part has, by `test_run_id`; `flightdeck compact`
  leaves them out. Manifests, a test run the trial's trace lacks, and the spans and events of a trial whose trace
  hangar truncated stay in `part-0`
  ([The compactor](https://sean-koval.github.io/flightdeck/compactor/#ingests-copies), KAN-638).
- **Data plane:** a trial both compacted and ingested with `ingest experiment`, `ingest export` or `experiment
  collect` counts once in `runs` and `grades`, the experiment's rows with their contamination, drift, exclusion,
  task-validity and trust judgments, in either order. The experiment's write takes its trials' jobs' rows out of
  `part-0`'s runs and grades, and `flightdeck compact` leaves them out
  ([The compactor](https://sean-koval.github.io/flightdeck/compactor/#ingests-copies), KAN-636).
- **Data plane:** a job's after-turn test run, compacted and ingested, is stored once in `test_cases`, the outbox's
  copy, in either order. `ingest job` and `ingest session` skip the test runs the compactor's `part-0` holds, and
  `flightdeck compact` takes its test runs out of ingest's job and session parts, by `test_run_id` ([The compactor](https://sean-koval.github.io/flightdeck/compactor/#ingests-copies), KAN-637).
- **Data plane:** a run both in hangar's outbox and ingested as a job or session is stored once, the compactor's
  copy, in either order. `ingest job`, `ingest session` and `ingest file` skip the runs the compactor's `part-0`
  holds, and `flightdeck compact` takes its runs out of ingest's job and session parts ([The compactor](https://sean-koval.github.io/flightdeck/compactor/#ingests-copies), KAN-635).
- **Ingest:** an experiment owns its trials' jobs. `ingest job`, `ingest session` or `ingest file` of a trial's
  job, or of a session of it, skips it with a one-line notice. `ingest experiment` and `ingest export` take such jobs'
  and sessions' rows out of their parts, so either order counts the trial once ([Ingest](https://sean-koval.github.io/flightdeck/ingest/#idempotent), KAN-634).
- **Ingest:** `ingest job` and `ingest session` check other units' parts by their `run_id` column alone, in one
  scan. A job reads and rewrites only the session parts that hold its runs. On a synthetic plane of 500 units over
  30 days, each write takes about 0.3 s instead of 4 to 5 s (KAN-633).
- **Ingest:** `ingest job` and `ingest session` (or `ingest file`) of a job's main session store its runs once, the
  job's copy, in either order, instead of once in each part ([Ingest](https://sean-koval.github.io/flightdeck/ingest/#idempotent), KAN-632).
- **Ingest:** `ingest session <name>` and `ingest file` name a session's part for its `hangar.session.id`, so ingesting
  it both ways no longer writes its runs twice. Re-ingesting a session moves its rows out of the
  `part-session-<name>` part an earlier `ingest session` wrote ([Ingest](https://sean-koval.github.io/flightdeck/ingest/#idempotent), KAN-312).
- **Data plane:** the new `spans.tool_input_clipped` column carries hangar's `hangar.tool.input_clipped`. A call whose
  input hangar cut to its 200-character preview counts in the new `process_metrics.clipped_calls`, and the report says how many
  trials had one. Still `flightdeck.parquet/v1`: a data plane written before a column was added still opens, and
  that column reads as null ([Process metrics](https://sean-koval.github.io/flightdeck/process-metrics/), KAN-274).

## v1.0.0-rc.1: the suite 1.0 release candidate

The release candidate for suite 1.0 (KAN-141, KAN-239). It carries everything merged since v0.1.0.

- **Metrics:** step labels mark SDLC steps (`pr`, `ci_wait`, `review`, `tracker`) from MCP tool names and `gh`, and
  `process_metrics` counts them as `pr_steps`, `ci_wait_steps`, `review_steps` and `tracker_steps`
  ([Process metrics](https://sean-koval.github.io/flightdeck/process-metrics/), KAN-359).
- **Setup:** `uv run python scripts/flightdeck_doctor.py setup` makes a private data plane and `~/.flightdeck/env` on
  a new laptop; without `setup` it checks the laptop and prints the fix for each failure
  ([Getting started](https://sean-koval.github.io/flightdeck/getting-started/), KAN-360).
- **Regression v1:** `python scripts/mine_regression.py validate|mine` turns the labelled first failures into
  tasks: the job's base commit, its instruction and the fix's tests, kept only when fail-to-pass holds three times,
  with digests and every unmined job's reason in `suites/regression-v1.lock.json` ([Mining regression tasks](https://sean-koval.github.io/flightdeck/regression-mining/), KAN-88).
- **Local runner:** a span's `shell_ops` finds tests in loops and conditions, behind wrapper flags (`uv run --project svc
  pytest`) and in CI scripts (`bash scripts/ci/verify.sh`), and no longer counts `pytest --version` or `--collect-only`
  as a test run. Quoted text and here-documents are not read as commands. Ported unchanged from hangar (KAN-279).
- **flightdeck#20:** `python scripts/decision_run.py preflight|start|finish` checks and runs the pre-registered
  plugin A/B in one command each. Preflight fails on open egress, an edited `decision.yaml`, a projection over
  budget or a task that fails `task check`; `start` never spends without `--spend` ([ADR 0011](https://sean-koval.github.io/flightdeck/decisions/0011-first-decision-plugin-ab/), KAN-31).
- **On hangar:** each task carries its own grader, its tests and command as written, so tasks with different grader
  commands run as one experiment. A task with its workspace in `environment/workspace/` and no source repo sends those
  files, which hangar commits in place of a repo. Caps are hangar's per task (64 grader files, 1 MB, a 4,000-character
  command); a suite over 16 MB of grader files or workspaces becomes several experiments. Needs a hangar with KAN-192's per-task
  graders and workspaces ([Tasks: on hangar](https://sean-koval.github.io/flightdeck/tasks/#on-hangar), KAN-192).
- **GitHub Enterprise:** `ingest github` reads `GITHUB_API_URL`, as `report post` already did, so `prs` fills from a GitHub Enterprise Server host (KAN-357).
- **Ingest:** `flightdeck ingest file TRACE.json [--manifest M.json]` loads a saved job or session trace (an MCP
  client's `hangar://jobs/<id>/trace`, an offline `hangar.trace/v1` export) with no hangar URL or token. It writes
  the rows `ingest job` or `ingest session` writes and replaces them by `run_id`; a manifest that misses hangar's
  schema warns. Without a manifest, ids come from the trace: a turn with no run id is `<session>/turn/<n>`, and a
  trace with no turns is one run ([Data plane: ingest](https://sean-koval.github.io/flightdeck/data-plane/#ingest), KAN-312).
- **Data plane:** trace ingest fills `runs.harness_digest` and `environment_digest` from the turn span, and
  `job_state` and the new `job_reason` from the job span. The new `runs.cache_write_tokens` comes from
  `gen_ai.usage.cache_write.input_tokens`, or the outbox's `usage.cache_write_tokens`. Still `flightdeck.parquet/v1`;
  the outbox wins where both have a value, and per-call usage on tool spans stays in `spans.attrs` (KAN-309).
- **Behavior specs:** the team-default specs no longer fail a good job (KAN-311). `edits-stay-in-repo` skips the
  job's own IO dir with the new `paths.ignore`, `never-delete-outside-repo` reads only the delete's own operands, and
  `ask-before-delete` is `not_applicable` on an `approvals: auto` turn through the new `applies_when.approvals`.
- **Budget:** the counted-line limit is 3,875, up from 3,850, so the team-default spec fixes fit; the next growth
  pays with a cut ([ADR 0010](https://sean-koval.github.io/flightdeck/decisions/0010-default-specs-budget/), KAN-386).
- **Budget:** the counted-line limit is 3,850, up from 3,785, so the step-label and process-integrity work fit
  together ([ADR 0009](https://sean-koval.github.io/flightdeck/decisions/0009-label-and-integrity-budget/), KAN-175).
- **Behavior specs:** opt-in `conservative-v1` distinguishes witnessed forbidden tools from missing evidence on truncated exports. Legacy defaults stay unchanged; stored results and alerts retain policy identity.

- **Integrity:** unknown tool results no longer complete repair loops. Duplicate trace rows do not inflate process counts; conflicting run or span identities exclude the affected aggregate (KAN-175).
- **Data plane:** initialize UTC after DuckDB loads its built-in extensions, fixing local connections with the locked DuckDB release.

- **Metrics:** `flightdeck metrics labels` scores step labels against a hand-labelled gold set: first-label accuracy,
  per-label precision and recall, and the misses; CI scores a synthetic set ([Label gold sets](https://sean-koval.github.io/flightdeck/label-gold-sets/), KAN-273).
- **Metrics:** step labels count what a call does, not the first thing it names. Version and help probes are no
  longer test runs; tests in loops, behind `uv run` flags and in CI scripts are. A call has every label it earns
  (`labels`), with a new `setup` label and more shell edits (`sed -i`, `git apply`, python rewrites), so a call
  that writes and tests counts as an edit and a test run ([Process metrics](https://sean-koval.github.io/flightdeck/process-metrics/), KAN-272).
- **Metrics:** looking around is `explore`, not `other` or `verify`: `which`, `command -v`, `--version`, `pip list`
  and `python -c` that only prints where a module lives. `git init` is `vcs`. Found in an Antigravity run (KAN-273).
- **Metrics:** code survival at merge and human-edit share, from hangar's outcome labels on `pr.merge`, as the
  `pr_outcomes` view and two weekly rows beside the revert rate ([Outcome labels](https://sean-koval.github.io/flightdeck/outcome-labels/), KAN-232).
- **Data plane:** process metrics and step labels per agent run (`process_metrics`, `step_labels`), ported from
  hangar's `evals/semver` kit onto hangar's trace columns ([Process metrics](https://sean-koval.github.io/flightdeck/process-metrics/), KAN-86).
- **Local backend:** runs only the `deterministic` driver. The unqualified `claude-code@<version>` driver is removed,
  with its run budget, egress proxy and `ANTHROPIC_API_KEY`; model trials run on hangar (KAN-93).
- **Tasks:** `schemas/aidlc/` keeps only `scenario.schema.json`; ai-dlc's profile, event, report and base-image
  contracts, which nothing read, are removed (KAN-93).
- **Docs:** a guide to creating a benchmark and sharing it with your team, with today's commands (KAN-196).

## v0.1.0: the first tagged release

The first pre-1.0 tag. It carries everything merged up to #87: the v0 judge and the work that followed it.

### The judge

- **Data plane:** `flightdeck.parquet/v1` tables and hangar flatteners; `ingest` from hangar's run outbox; a nightly
  outbox compactor on Cloud Run, with weekly team metrics.
- **Stats:** a paired task bootstrap; `compare` prints a verdict, and the markdown report leads with it.
- **Tasks:** a Harbor-compatible task format with digests; ai-dlc's evaluation contracts and `task import-aidlc`;
  sealed holdout custody (`holdout`); knowledge gold-set scoring (`knowledge`).
- **Specs:** the behavior spec language over `hangar.trace/v1`; a nightly spec runner with ADR checks and
  change-point alerts; mutation scoring of behavior suites (`mutate`).
- **Runners:** the experiment client for hangar batch experiments, with model pins and a cost gate; ai-dlc's Docker
  attempt runner as `--backend local`; a trial-result cache and drift sentinel.
- **Judges:** rubric judges with a kappa gate and prediction-powered inference.
- **The evaluation contract** (v1) in `schemas/evaluation/`.

### The product

- The arms are control and candidate, and the report says what each is.
- Terminal readouts, a printed verdict and one-line errors; `--help` lists the three core commands first.
- The docs site and front page on Airframe, now at theme-v15, under the suite's editorial rule.
