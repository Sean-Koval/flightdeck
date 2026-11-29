# What flightdeck reads

The hangar interfaces flightdeck reads, how each one is checked, and the schema copies it checks them against.

Only hangar's versioned interfaces and the Parquet data plane, never hangar's database or data directory
([ADR-0001](decisions/0001-boundary-with-hangar.md)).

<div class="af-table--names" markdown>

| Interface | What it is | Read by |
| --- | --- | --- |
| `hangar.manifest/v1` | The effective harness manifest a turn ran with (hangar [`manifest.schema.json`](https://github.com/Sean-Koval/hangar/blob/main/docs/api/manifest.schema.json)) | `ingest`, `experiment collect`, and the compactor (`manifest.json`), into `manifests` |
| `hangar.trace/v1` | A turn's, job's or session's OTLP/JSON trace export (hangar [`traces.md`](https://github.com/Sean-Koval/hangar/blob/main/docs/api/traces.md)) | `ingest`, `experiment collect`, and the compactor (`trace.otlp.json`), into `spans`, `events`, `test_cases` |
| `hangar.experiment/v1` | An experiment's index of trials, `GET /api/experiments/{id}` (hangar [`experiment.schema.json`](https://github.com/Sean-Koval/hangar/blob/main/docs/api/experiment.schema.json)) | `ingest experiment`, `ingest export`, `experiment status` and `collect`, into `runs`, `grades` |
| `hangar.run/v1` | One finished run's `run.json` in hangar's GCS outbox (hangar [`outbox.md`](https://github.com/Sean-Koval/hangar/blob/main/docs/api/outbox.md)), with `tests.json` (`hangar.tests/v1`) and, for a trial, `grade.json` (`hangar.grade/v1`) | `compact`, into `runs`, `test_cases`, `grades` |
| `hangar.job_event/v1` | A fact about a job that arrives after its runs (`pr.open`, `review.first`, `pr.merge`, `pr.close`, `revert`, `abandon`, `label`), under `v1/jobs/{date}/{job_id}/events/` (`$defs.job_event` in `run.schema.json`) | `compact`, into `job_events` |

</div>

How they're checked:

- **Manifests and experiment indexes** are validated against the vendored JSON Schemas ([below](#the-vendored-schemas)). A mismatch warns and
  the ingest goes on. A document whose `schema` isn't `hangar.manifest/v1` or `hangar.experiment/v1` is refused.
- **Traces** have no JSON Schema: the resource's `hangar.trace.schema` must be `hangar.trace/v1`, and unknown
  attributes are kept in `attrs`.
- **Outbox objects** (`run.json`, job events) aren't validated at compaction; the compactor keeps what it understands.
  The test fixtures that stand in for them are checked against the vendored `run.schema.json`.

flightdeck also reads GitHub REST for closed pull requests (`ingest github` → `prs`) and ADRs from git
(`check run --adrs`).

## The vendored schemas

`src/flightdeck/dataplane/hangar_schemas/` holds `experiment.schema.json`, `manifest.schema.json` and
`run.schema.json`, copied from hangar commit
[`6dc8a39`](https://github.com/Sean-Koval/hangar/commit/6dc8a395639c164dd884f10f8baa32ba2cc85c49) (2026-10-17;
`SOURCE.json`). They lag hangar's main. Since then hangar has added, within v1:

- `hangar.experiment/v1`: a variant's `harness_lock`, `harness_revision`, `harness_digest`, `pin_set` and
  `model_source` (and `harness_lock` as a `model_concrete_basis`). Then a task's `task_digest`, a trial's `pin_set`
  and `cached`; the spec's `pin_sets`, `task_digests`, `cache_record` and `source`.
- `hangar.run/v1`: the `pr.ready` job event, and `counted` and `agent_run_id` on test runs;
- `hangar.manifest/v1`: nothing.

flightdeck also reads an optional field hangar does not write yet: `description` on each of `pins.variants`. It
says in a line what the arm is (*the review skill*). The report names the arms with it, or else by name. An experiment index may add it by hand.

So the index of an experiment whose variants run from harness locks fails the vendored check:
`model_concrete_basis: harness_lock` isn't in its enum. Ingest warns and goes on, and the new fields stay in the raw
JSON.

`python scripts/sync_hangar_schemas.py --hangar ../hangar` refreshes the copies. That refresh goes with accepting
`harness_lock` variants in `experiment run`, which refuses them today (`VARIANT_KEYS` in
`src/flightdeck/runners/hangar.py`). That needs counted lines, and the [line budget](decisions/0005-post-v0-budget.md)
has none left, so both wait for a new budget ADR.

## Next

<div class="af-next" markdown>
- [Contracts](contracts.md) What flightdeck writes, and the `flightdeck.parquet/v1` columns.
- [The pin set](pin-set.md) The fields a trial is pinned by, and where each lands.
- [Ingest](ingest.md) The commands that read these interfaces.
- [ADR 0001: Boundary with hangar](decisions/0001-boundary-with-hangar.md) Why only these interfaces.
</div>
