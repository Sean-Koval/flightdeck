# Contracts

What flightdeck reads and writes, the files a team commits, and the pin set it judges trials by.

<figure class="af-figure af-figure--scroll" markdown>
--8<-- "docs/assets/flow-contracts.svg"
<figcaption>Five hangar interfaces in; the data plane, the weekly metrics and the report out</figcaption>
</figure>

Contracts are additive within their versions. A new optional field is not a new version; removing or renaming
one is.

## What flightdeck reads

Only hangar's versioned interfaces and the Parquet data plane, never hangar's database or data directory
([ADR-0001](decisions/0001-boundary-with-hangar.md)). [What flightdeck reads](contracts-reads.md) lists the five
interfaces and how each is checked, with [the vendored schemas](contracts-reads.md#the-vendored-schemas){ #the-vendored-schemas }.

## What flightdeck writes

| Contract | What | Where | Defined in |
| --- | --- | --- | --- |
| `flightdeck.parquet/v1` | The data plane: one table per kind of record, partitioned by day | `<root>/<table>/dt=YYYY-MM-DD/part-*.parquet`, `<root>` = `FLIGHTDECK_DATA_URI` (private) | `src/flightdeck/dataplane/schema.py`; [Data plane](data-plane.md); [columns below](#flightdeckparquetv1-columns) |
| `flightdeck.spec/v1` | Behavior specs and ADR `checks:`: YAML predicates over `hangar.trace/v1` | Team specs in the private data repository; public examples in [`specs/examples/`](https://github.com/Sean-Koval/flightdeck/tree/main/specs/examples) | `src/flightdeck/specs/lang.py`; [Behavior specs](behavior-specs.md) |
| `flightdeck.weekly/v1` | The weekly team metrics as JSON (and markdown) | `<reports>/weekly/<week>.json`, `<week>.md`, `latest.json`, `<reports>` = `FLIGHTDECK_REPORTS_URI` | [`weekly.schema.json`](https://github.com/Sean-Koval/flightdeck/blob/main/src/flightdeck/metrics/weekly.schema.json); [Data plane](data-plane.md#flightdeckweeklyv1) |
| `hangar.experiment/v1` spec | What `experiment run` submits: graded tasks, variants, trials, budgets | `POST /api/experiments` on hangar | [Running experiments](runners.md) |
| Report | One markdown comment per experiment, first line `<!-- flightdeck:report:<experiment> -->`, updated in place | The pull request or issue named by `--post` / `--to` | [Reports](reports.md) |

In the private data repository flightdeck also writes `holdouts/manifest.json` and `holdouts/results/<set>.json`
([Holdouts](holdouts.md)), the knowledge suite's `manifest.json` ([Knowledge evals](knowledge-evals.md)) and a
rubric's `<rubric>.calibration.json` ([Judges](judges.md)).

### `flightdeck.parquet/v1` columns

<!-- generated:parquet by scripts/docs_reference.py -->

Every table also has `run_id`, `source` and `dt` (`flightdeck.parquet/v1`; `dt` is the partition, in the path). A column with no type is text. Open a table for its columns.

**Flattened from hangar**

<details markdown="1">
<summary><code>runs</code>: 55 columns</summary>

<div class="af-table--names" markdown>

| Column | Type |
| --- | --- |
| `job_id` |  |
| `session_id` |  |
| `turn` | int |
| `experiment_id` |  |
| `trial_key` |  |
| `task_id` |  |
| `variant` |  |
| `trial` | int |
| `person` |  |
| `repo` |  |
| `environment` |  |
| `harness` |  |
| `harness_version` |  |
| `model_id` |  |
| `outcome` |  |
| `reason` |  |
| `outcome_class` |  |
| `infra_reason` |  |
| `excluded` | bool |
| `attempt` | int |
| `config_digest` |  |
| `harness_digest` |  |
| `environment_digest` |  |
| `manifest_digest` |  |
| `base_sha` |  |
| `cost_usd` | float |
| `cost_source` |  |
| `input_tokens` | int |
| `output_tokens` | int |
| `cache_read_tokens` | int |
| `cache_write_tokens` | int |
| `started_at` | timestamp |
| `finished_at` | timestamp |
| `verify_passed` | bool |
| `pr_url` |  |
| `pr_number` | int |
| `merged` | bool |
| `merged_by` |  |
| `diff_files` | list of strings |
| `drift` | list of strings |
| `truncated` | bool |
| `task_invalid` | bool |
| `contaminated` | bool |
| `grade_trust` |  |
| `job_source` |  |
| `job_turn` | int |
| `job_state` |  |
| `job_reason` |  |
| `steers` | int |
| `questions` | int |
| `untrusted` | bool |
| `tainted` | bool |
| `task_digest` |  |
| `variant_digest` |  |
| `variant_description` |  |

</div>

</details>

<details markdown="1">
<summary><code>spans</code>: 28 columns</summary>

<div class="af-table--names" markdown>

| Column | Type |
| --- | --- |
| `trace_id` |  |
| `span_id` |  |
| `parent_span_id` |  |
| `job_id` |  |
| `session_id` |  |
| `environment` |  |
| `person` |  |
| `kind` |  |
| `name` |  |
| `start_ns` | int |
| `end_ns` | int |
| `seq` | int |
| `seq_end` | int |
| `status_code` | int |
| `tool_kind` |  |
| `tool_name` |  |
| `tool_input` |  |
| `tool_input_clipped` | bool |
| `tool_output` |  |
| `tool_ok` | bool |
| `shell_ops` | list of strings |
| `file_repo_path` |  |
| `mcp_server` |  |
| `mcp_tool` |  |
| `skill_name` |  |
| `approval_status` |  |
| `approval_by` |  |
| `attrs` |  |

</div>

</details>

<details markdown="1">
<summary><code>events</code>: 10 columns</summary>

<div class="af-table--names" markdown>

| Column | Type |
| --- | --- |
| `trace_id` |  |
| `span_id` |  |
| `span_kind` |  |
| `name` |  |
| `time_ns` | int |
| `seq` | int |
| `file_repo_path` |  |
| `file_op` |  |
| `text` |  |
| `attrs` |  |

</div>

</details>

<details markdown="1">
<summary><code>manifests</code>: 28 columns</summary>

<div class="af-table--names" markdown>

| Column | Type |
| --- | --- |
| `digest` |  |
| `config_digest` |  |
| `captured_at` | timestamp |
| `subject_kind` |  |
| `session_id` |  |
| `turn` | int |
| `job_id` |  |
| `person` |  |
| `harness_name` |  |
| `harness_version` |  |
| `harness_locked` |  |
| `harness_mode` |  |
| `harness_digest` |  |
| `model_id` |  |
| `model_policy` |  |
| `model_provider` |  |
| `skills_effective` | list of strings |
| `mcp_servers` | list of strings |
| `hooks` | list of strings |
| `approvals` |  |
| `egress_mode` |  |
| `environment_name` |  |
| `environment_spec_digest` |  |
| `environment_digest` |  |
| `knowledge_snapshot` |  |
| `repo_url` |  |
| `base_sha` |  |
| `json` |  |

</div>

</details>

<details markdown="1">
<summary><code>grades</code>: 9 columns</summary>

<div class="af-table--names" markdown>

| Column | Type |
| --- | --- |
| `experiment_id` |  |
| `trial_key` |  |
| `command` |  |
| `exit_code` | int |
| `applied` | bool |
| `seconds` | float |
| `error` |  |
| `data` |  |
| `grader_digest` |  |

</div>

</details>

<details markdown="1">
<summary><code>test_cases</code>: 19 columns</summary>

<div class="af-table--names" markdown>

| Column | Type |
| --- | --- |
| `trace_id` |  |
| `test_run_id` |  |
| `suite` |  |
| `status` |  |
| `run_kind` |  |
| `trusted` | bool |
| `exit_code` | int |
| `total` | int |
| `passed` | int |
| `failed` | int |
| `errors` | int |
| `skipped` | int |
| `complete` | bool |
| `flaky` | int |
| `time_ns` | int |
| `case_name` |  |
| `case_status` |  |
| `case_outcome` |  |
| `sha` |  |

</div>

</details>

**From the outbox and GitHub**

<details markdown="1">
<summary><code>job_events</code>: 16 columns</summary>

<div class="af-table--names" markdown>

| Column | Type |
| --- | --- |
| `job_id` |  |
| `kind` |  |
| `ts` | timestamp |
| `job_source` |  |
| `repo` |  |
| `person` |  |
| `environment` |  |
| `session_id` |  |
| `run_ids` | list of strings |
| `pr_url` |  |
| `pr_number` | int |
| `untrusted` | bool |
| `reason` |  |
| `by` |  |
| `green_to_merge_seconds` | float |
| `data` |  |

</div>

</details>

<details markdown="1">
<summary><code>prs</code>: 11 columns</summary>

<div class="af-table--names" markdown>

| Column | Type |
| --- | --- |
| `repo` |  |
| `number` | int |
| `url` |  |
| `title` |  |
| `author` |  |
| `author_bot` | bool |
| `created_at` | timestamp |
| `merged_at` | timestamp |
| `closed_at` | timestamp |
| `merge_sha` |  |
| `reverts` | int |

</div>

</details>

**Written by flightdeck**

<details markdown="1">
<summary><code>spec_results</code>: 8 columns</summary>

<div class="af-table--names" markdown>

| Column | Type |
| --- | --- |
| `spec_id` |  |
| `spec_source` |  |
| `scope` |  |
| `result` |  |
| `repo` |  |
| `harness_digest` |  |
| `knowledge_snapshot` |  |
| `observation_policy` |  |

</div>

</details>

<details markdown="1">
<summary><code>trial_reuse</code>: 4 columns</summary>

<div class="af-table--names" markdown>

| Column | Type |
| --- | --- |
| `experiment_id` |  |
| `task_id` |  |
| `variant` |  |
| `age_days` | float |

</div>

</details>

<details markdown="1">
<summary><code>judge_labels</code>: 6 columns</summary>

<div class="af-table--names" markdown>

| Column | Type |
| --- | --- |
| `rubric` |  |
| `rubric_digest` |  |
| `judge` |  |
| `label` | float |
| `rationale_digest` |  |
| `status` |  |

</div>

</details>

<!-- /generated:parquet -->

## Files a team commits

A suite, `decision.yaml`, `budgets.yaml`, `task.toml`, a rubric and an ADR with `checks:`.
[Files a team commits](contracts-files.md) has each file's keys, its reader and where it lives.

## The pin set

The seam between hangar and flightdeck is a trial run against an immutable pin set. [The pin set](pin-set.md) has
each field, what hangar records today and where it lands in the data plane.

## Next

<div class="af-next" markdown>
- [Data plane](data-plane.md) The tables behind `flightdeck.parquet/v1`, and how they are filled.
- [CLI reference](cli.md) Every command and option, generated from the code.
- [ADR 0001: Boundary with hangar](decisions/0001-boundary-with-hangar.md) Why only these interfaces.
- [Concepts](concepts.md) The words the contracts use.
</div>
