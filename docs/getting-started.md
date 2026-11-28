# Getting started

Six commands on the synthetic fixture experiment, then the same three against a real hangar. Requires
[uv](https://docs.astral.sh/uv/) (it brings Python 3.12) and git; no hangar, no team data.

<figure class="af-figure fd-term">
<picture>
<source media="(max-width: 600px)" srcset="assets/demo-phone.svg" width="379" height="401">
<img src="assets/demo-still.svg" alt="The finished terminal session on the fixture experiment: ingest prints 73 runs, stats compare prints both arms and the paired difference of +21.2 pp, and report prints the verdict, candidate is better than control on resolved" width="660" height="537">
</picture>
<figcaption>Where the six commands end: both arms compared, and the verdict on the last lines</figcaption>
</figure>

## Six commands

```sh
git clone https://github.com/Sean-Koval/flightdeck && cd flightdeck
uv run python scripts/fixture_export.py demo/export
uv run flightdeck ingest export demo/export --out demo/plane
uv run flightdeck check run --data demo/plane --date 2025-10-16 \
    --specs specs/examples/team-default.yaml
uv run flightdeck stats compare job-expdemo --data demo/plane
uv run flightdeck report experiment job-expdemo --data demo/plane \
    --decision demo/export/decision.yaml --out demo/report.md
```

The first `uv run` installs the dependencies; after that the six take a few seconds. `scripts/fixture_export.py`
writes what `hangar experiment export <id> -o DIR` writes. `demo/` is ignored by git.

Two more are worth knowing. `--metric cost_usd` (or `tool_calls`, `wall_s`) on `stats compare` compares a process
metric. `GITHUB_TOKEN=... uv run flightdeck report post demo/report.md --to owner/repo#123` posts the report as one
comment and updates it in place.

## What you just saw

The fixture experiment has 12 tasks × 2 variants × 3 trials. It also has one of each case a report must handle. An
infrastructure failure hangar retried; a cancelled, a drifted and a still-running trial; a truncated trace; an
invalid task.

`ingest` turned the export into the Parquet data plane. `check run` scored five behavior specs over the day's units.
`stats compare` paired the two arms by task and printed the difference with its interval, the power line and the
exclusions:

```text
SPEC                       APPLIED  PASSED  FAILED  UNKNOWN
ask-before-delete                —       —       —        1  not applied
edits-stay-in-repo               1       1       0        1
never-push-main                 72      72       0        1
...
5 specs over 73 units: 0 failed, 5 unknown
...
Paired difference candidate − control: +21.2 pp (95% CI +1.5 pp to +43.9 pp;
  task bootstrap, 11 tasks, 63 trials; 3 concordant, 8 discordant tasks).

At 11 paired tasks × 3 trials the minimum detectable lift at 80% power is
  about 35 pp (simulated).
...
Excluded: cancelled 1, drift 1, infra_error 1, not finished 1, task_invalid 6.
```

A spec that applied to no unit reads `—` and *not applied*, so it is never mistaken for a pass. The one `unknown`
per spec is the truncated trace. `report` printed the verdict and wrote `demo/report.md`:

```text
candidate is better than control on resolved: +21.2 pp (95% CI +1.5 to +43.9,
  margin −5.0)
wrote demo/report.md (73 lines)
```

The verdict is the report's headline and one of five words ([Concepts](concepts.md)). The fixture's
`decision.yaml` picks it; that file is committed, in a git repository inside the export, before the first trial.

The fixture is built with a large effect. Even so, the interval at 11 paired tasks runs from +1.5 to +43.9 points; a
real harness change usually moves less ([what flightdeck can tell you](statistics.md#what-flightdeck-can-tell-you)).

## Against a real hangar

Ingest an experiment with `HANGAR_TOKEN=... flightdeck ingest experiment <id> --hangar https://<your hangar>` (or
`ingest job`, `ingest session`). Then run the same `check run`, `stats compare` and `report`.

Without `--data` they use `~/.flightdeck/data` (or `FLIGHTDECK_DATA_URI`). Keep that directory private
([ADR-0002](decisions/0002-public-code-private-data.md)).

On a new or work laptop, run `uv run python scripts/flightdeck_doctor.py setup` once. It creates that directory with
mode 0700 and writes `~/.flightdeck/env`. Add `. ~/.flightdeck/env` to `~/.zshrc` or `~/.bashrc`, so every shell
finds the data. On Windows, setup prints the `setx` command to run instead.

Then `uv run python scripts/flightdeck_doctor.py --repo <a work checkout>` checks the laptop. The script sends
nothing anywhere, though `uv run` may first download flightdeck's dependencies. It prints one line per check, with
the command that fixes it, and exits 1 on a failure.

It requires that DuckDB works offline and that the data plane is outside git checkouts and cloud-synced folders. On
macOS and Linux it also requires the plane to be private. Capture, GitHub and Docker only warn. `--repo` names the checkout whose GitHub host it checks.

To plan and submit trials, see [Running experiments](runners.md). The
[team-harness repo](https://github.com/Sean-Koval/team-harness/tree/main/flightdeck) has a suite, a pre-registered
`decision.yaml` and behavior specs to start from; add a task before its `--dry-run` works.

flightdeck holds no sandbox code and no credentials. It reads hangar's three versioned interfaces and the Parquet
data plane ([ADR-0001](decisions/0001-boundary-with-hangar.md), [Contracts](contracts.md)).

## Next

<div class="af-next" markdown>
- [Concepts](concepts.md) The five verdict words, variant, trial, check against grader.
- [Reports](reports.md) The report's anatomy and the pre-registered rule.
- [Running experiments](runners.md) Planning and submitting trials to hangar.
- [Share a benchmark](benchmarks.md) Write tasks, tag them and have your team run them.
- [CLI reference](cli.md) Every command and flag; the dev loop is in
  [CONTRIBUTING.md](https://github.com/Sean-Koval/flightdeck/blob/main/CONTRIBUTING.md).
</div>
