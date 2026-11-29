# Data plane

flightdeck reads hangar's runs from Parquet files, never from a live hangar, so reports work while hangar's sandbox
pools are off. The contract is `flightdeck.parquet/v1`.

<figure class="af-figure af-figure--scroll" markdown>
--8<-- "docs/assets/flow-data-plane.svg"
<figcaption>Two ways in (the nightly compactor, ingest on demand), one set of tables out</figcaption>
</figure>

hangar writes each finished run once to a GCS outbox (`hangar.run/v1`, hangar `docs/api/outbox.md`). The nightly
[compactor](#compactor) turns it into these tables, and DuckDB queries them (ADR-0001 point 3). For one experiment's
results right away, the same flatteners run over `hangar experiment export` and REST exports ([ingest](#ingest)).

Code: `src/flightdeck/dataplane/`. `schema.py` holds the tables, `flatten.py` the flatteners, `duck.py` the views,
`compact.py` the compactor and `github.py` the `prs` table.

## Layout and versioning

```
<root>/<table>/dt=YYYY-MM-DD/part-*.parquet      zstd; dt is in the path (hive partitioning), not the file
```

`<root>` is `FLIGHTDECK_DATA_URI`: a local directory or a private `gs://` bucket (ADR-0002). Each file's schema
metadata carries `flightdeck.schema = flightdeck.parquet/v1` and its table name.

Within v1, columns are only added; removing or renaming one is v2. Rows are wide and denormalized: resource
attributes (job, session, environment, person) are copied onto every span row.

Every row has `run_id`, `source` and `dt`. `source` is `job`, `session`, `experiment`, `shadow`, or `local` for the
[local backend](local.md).

## Tables

One table per kind of record: `runs`, `spans`, `events`, `manifests`, `grades`, `test_cases`, `job_events` and `prs`,
plus the three flightdeck writes itself. [Data plane tables](data-plane-tables.md) has each one's grain and source.

| Was here | Now in |
| --- | --- |
| <span id="what-the-outbox-adds"></span>What the outbox adds | [Data plane tables](data-plane-tables.md#what-the-outbox-adds) |
| <span id="what-flightdeck-writes-itself"></span>What flightdeck writes itself | [Data plane tables](data-plane-tables.md#what-flightdeck-writes-itself) |
| <span id="nullable-until-hangar-emits-them"></span>Nullable until hangar emits them | [Data plane tables](data-plane-tables.md#nullable-until-hangar-emits-them) |

## Decoding

OTLP/JSON per opentelemetry-proto 1.11.1: `intValue` is a decimal string, lists are `arrayValue.values`,
`kvlistValue` becomes a dict. Unknown attributes are kept in `attrs`, never an error, since hangar adds fields within
v1. A different `hangar.trace.schema`, manifest or experiment schema is refused.

hangar redacts every export. The flatteners also mask anything that still looks like a credential (private keys,
GitHub, Anthropic/OpenAI, AWS and Slack tokens) as `***`. They clip event text to 2,000 characters.

## Ingest

`flightdeck ingest` pulls one experiment, job or session from hangar now, or reads an export. It is idempotent and
validated against hangar's schemas. [Ingest](ingest.md) has the commands, the token scopes and the rules.

## Compactor

`flightdeck compact` turns hangar's outbox into these tables every night, as a Cloud Run job.
[The compactor](compactor.md) has the partitions, late arrivals, its identity and the runbook.

## `flightdeck.weekly/v1`

[`flightdeck metrics weekly`](metrics.md) writes `<reports>/weekly/<week>.json`, `<week>.md` and `latest.json`, with
`FLIGHTDECK_REPORTS_URI` = `gs://<team>-flightdeck/reports`. hangar's standup line and digest read `latest.json` and
never recompute.

JSON Schema:
[`src/flightdeck/metrics/weekly.schema.json`](https://github.com/Sean-Koval/flightdeck/blob/main/src/flightdeck/metrics/weekly.schema.json),
additive within v1.

<div class="af-table--names" markdown>

| Field | Meaning |
| --- | --- |
| `schema`, `week`, `start`, `end` | `flightdeck.weekly/v1`; the ISO week (`2026-W45`), its Monday and the next Monday (UTC) |
| `scope` | `{person, repo}`; both null in the shared files |
| `metrics` | one object per metric in [metrics.md](metrics.md): rates as `{k, n, rate, ci95}` (Wilson 95%; null when `n` is 0), `review_wait` and `green_to_merge` as `{n, p50_h, p90_h}`, the rest as `{n, value}`; `abandon.by_reason` maps reason to count |
| `trailing` | the four weeks ending with `week`, oldest first, each `{week, metrics}` |

</div>

## Querying

<figure class="af-figure fd-term af-figure--scroll" markdown>
![A flightdeck query on the fixture's data plane: select variant and a count of graded runs, joined with grades and grouped by variant; the result is 35 for candidate and 35 for control, tab-separated](assets/query.svg){ width=660 }
<figcaption>SQL over the fixture's data plane: 35 graded runs in each arm</figcaption>
</figure>

```sh
flightdeck query "select variant, count(*) from runs join grades using (run_id) group by 1" --data ./plane
```

`duck.connect(uri)` registers one view per table (`read_parquet(..., hive_partitioning=true, union_by_name=true)`).
A table without files is an empty view of its schema. Timestamps are shown in UTC.

For `gs://`, install the `gcs` extra (below, or `pip install 'flightdeck[gcs]'`). DuckDB then reads
through gcsfs with your Google application-default credentials (`gcloud auth application-default login`). Without it,
DuckDB's `httpfs` is loaded and the caller supplies a DuckDB GCS secret (HMAC keys). flightdeck holds no credentials
either way.

```sh
uv sync --extra gcs
flightdeck query "select count(*) from runs" --data gs://<private-bucket>/plane
```

Truncated exports (`hangar.export.truncated`, hangar's 20,000-item cap) set `runs.truncated`. Process metrics (tool
calls, cost, wall time) leave those trials out by default and say so; outcome metrics keep them.

## Size

About 1.5 MiB of OTLP per run gives roughly 1.5 GiB a month as zstd Parquet at the team's volume. DuckDB over Parquet
is enough until about 1 TB.

## Next

<div class="af-next" markdown>
- [Contracts](contracts.md) The column tables of `flightdeck.parquet/v1`, generated from the code.
- [Running experiments](runners.md#collecting) How `collect` fills the plane.
- [Behavior specs](behavior-specs.md) The SQL evaluator over these tables.
- [Weekly metrics](metrics.md) The scorecard computed from them.
</div>
