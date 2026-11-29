"""Ingest from hangar without the GCS outbox: an experiment over REST or from `hangar experiment export -o DIR`, or a
job's or session's trace over REST or from a saved file, into the local `flightdeck.parquet/v1` layout.

REST ingest first writes the same files `hangar experiment export` writes, streamed to `<out>/raw/<id>/`, then reads
them like an export, so both paths produce identical rows and nothing large is held in memory. Each ingest unit (an
experiment, a job, a session) owns one Parquet part per table and day; re-ingesting replaces its rows by `run_id`, so
it adds no duplicates, and work ingested as two units (a job and its session, a trial and its job) is stored once.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import urllib.error
import urllib.parse
import urllib.request
from functools import cache
from importlib.resources import files
from pathlib import Path
from typing import Any

import duckdb
import fsspec
import typer

from flightdeck.dataplane import compact, flatten, schema
from flightdeck.runners.hangar import pin_problems

DEFAULT_OUT = "~/.flightdeck/data"
Tables = dict[str, list[flatten.Row]]


class NotFound(ValueError):
    """Hangar answered 404: the record is missing, or the token's owner may not see it (owner scoping, 0014 §1).
    Reported as one line by the entry point (`cli.run`), like any other wrong id or path."""


def _get(base: str, path: str, token: str | None, dest: Path | None = None, missing: bool = False) -> Any:
    """GET a hangar REST path as JSON, or stream it to `dest` (returns None then, and on a 404 when `missing`)."""
    headers = {"Accept": "application/json"} | ({"Authorization": f"Bearer {token}"} if token else {})
    req = urllib.request.Request(base.rstrip("/") + path, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            if dest is None:
                return json.load(resp)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("wb") as f:
                shutil.copyfileobj(resp, f)
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        if not missing:
            raise NotFound(f"{path}: not found, or not visible to this token (a member token sees only its "
                           "owner's records)") from None


def fetch_experiment(exp_id: str, base: str, token: str | None, dest: Path) -> Path:
    """Write an experiment's index and its trials' manifest/trace files to `dest`, in `hangar experiment export`'s
    layout (`index.json`, `trials/<task>__<variant>__<n>[~<attempt>]/{manifest,trace}.json`)."""
    index = _get(base, f"/api/experiments/{urllib.parse.quote(exp_id, safe='')}", token)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    for t in index.get("trials") or []:
        for name, link in (t.get("links") or {}).items():
            if name in ("manifest", "trace") and link:
                _get(base, link, token, dest / "trials" / flatten.trial_ref(t).replace("/", "__") / f"{name}.json")
    return dest


def _vendored(name: str) -> Any:
    return json.loads(files(__package__).joinpath(f"hangar_schemas/{name}").read_text(encoding="utf-8"))


@cache
def _validator(name: str) -> Any:
    import jsonschema

    return jsonschema.Draft202012Validator(_vendored(name))


def validate(doc: dict, name: str, what: str) -> None:
    """Warn (never fail) when a document doesn't match the vendored hangar schema; the flatteners keep what they can."""
    if errors := sorted(_validator(name).iter_errors(doc), key=str):
        pin = _vendored("SOURCE.json")["commit"][:12]
        typer.secho(f"warning: {what} does not match hangar {name} (vendored at {pin}): {errors[0].message} "
                    f"(+{len(errors) - 1} more)", fg="yellow", err=True)


def read_export(d: Path) -> Tables:
    """Rows for every table from a `hangar experiment export` directory. A trial's spans, events and test results take
    the trial's `run_id`; its run row is the index's (one per trial key), marked truncated when its trace was."""
    index = json.loads((d / "index.json").read_text(encoding="utf-8"))
    validate(index, "experiment.schema.json", f"{d}/index.json")
    for problem in pin_problems(index):  # hangar's model rule, as `experiment run` and `status` apply it
        typer.secho(f"warning: {index.get('id')}: {problem}", fg="yellow", err=True)
    exp = flatten.flatten_experiment(index)
    out: Tables = {name: [] for name in schema.TABLES} | {"grades": exp["grades"]}
    seen: set[str] = set()
    for run in exp["runs"]:
        tdir = d / "trials" / run["run_id"].removeprefix(f"{index['id']}/").replace("/", "__")
        if (tdir / "manifest.json").is_file():
            m = json.loads((tdir / "manifest.json").read_text(encoding="utf-8"))
            if m.get("digest") not in seen:
                seen.add(m.get("digest"))
                validate(m, "manifest.schema.json", f"{tdir}/manifest.json")
                out["manifests"].append({**flatten.flatten_manifest(m, "experiment"), "run_id": run["run_id"]})
        if (tdir / "trace.json").is_file():
            rows = flatten.flatten_trace(json.loads((tdir / "trace.json").read_text(encoding="utf-8")))
            run["truncated"] = any(r["truncated"] for r in rows["runs"])
            for table in ("spans", "events", "test_cases"):
                out[table] += [{**r, "run_id": run["run_id"], "source": "experiment"} for r in rows[table]]
        out["runs"].append(run)
    return out


def with_manifests(rows: Tables, manifests: Any) -> Tables:
    """A trace's rows and its turns' manifests (`(manifest, where)` pairs), as `ingest job|session|file` write them."""
    out: Tables = {name: [] for name in schema.TABLES} | rows
    for m, what in manifests:
        validate(m, "manifest.schema.json", what)
        out["manifests"].append(flatten.flatten_manifest(m, rows["runs"][0]["source"] if rows["runs"] else "session"))
    return out


def trace_units(doc: dict) -> list[str]:
    """A trace's unit for every command: `job-<id>`, or `session-<hangar.session.id>` then legacy `session-<name>`."""
    res = flatten.otlp_attrs(((doc.get("resourceSpans") or [{}])[0].get("resource") or {}).get("attributes", []))
    job = res.get("hangar.export.scope", "job") == "job" and res.get("hangar.job.id")
    return [f"job-{job}"] if job else [f"session-{res.get(k)}" for k in ("hangar.session.id", "hangar.session.name")]


def fetch_trace(kind: str, name: str, base: str, token: str | None, turn: int | None = None) -> tuple[list, Tables]:
    """A job's or session's units (`trace_units`) and rows over REST, with the manifest of each turn its trace holds."""
    path = f"/api/{kind}s/{urllib.parse.quote(name, safe='')}"
    rows = flatten.flatten_trace(doc := _get(base, f"{path}/trace" + (f"?turn={turn}" if turn else ""), token))
    got = ((_get(base, f"{path}/manifest?turn={n}", token, missing=True), f"{kind} {name} turn {n} manifest")
           for n in [r["turn"] for r in rows["runs"] if r.get("turn") is not None])
    return trace_units(doc), with_manifests(rows, ((m, what) for m, what in got if m is not None))


def read_trace_file(trace: Path, manifests: list[Path]) -> tuple[list, Tables]:
    """A saved trace's units (`trace_units`) and rows, with its manifests, as REST ingest loads them."""
    return trace_units(doc := json.loads(trace.read_text(encoding="utf-8"))), with_manifests(
        flatten.flatten_trace(doc), [(json.loads(p.read_text(encoding="utf-8")), str(p)) for p in manifests])


def write_unit(tables: Tables, out: str, unit: str, *legacy: str) -> dict[str, int] | None:
    """Merge one unit's rows into `out`, replacing rows of a re-ingested `run_id` in its part and `legacy` ones'. Work
    stored twice is kept once, by `rank`: the compactor's `part-0` (the outbox's copy), an experiment's (it owns its
    trials' jobs), a job's (richer rows), a session's. A unit takes such rows out of lower parts and skips those a
    higher one holds; a job or session an experiment holds is skipped whole, with a notice (None: nothing written).
    An experiment takes its trials' jobs' rows, bar manifests and those its copy lacks, out of `part-0`: it wins."""
    kind, rank = unit.partition("-")[0], {"session": 0, "job": 1, "experiment": 2, "0": 3}  # which copy is kept
    files = [str(p) for k in rank if kind in rank and k != kind for name in tables  # part-0, experiments: runs only
             if name == "runs" or rank[k] < 2 for p in Path(out).glob(f"{name}/dt=*/part-{k}*.parquet")]
    sql = "select distinct filename, run_id, job_id from read_parquet(?, filename = true, union_by_name = true)"
    found = {(Path(f).stem, r, j) for f, r, j in duckdb.connect().execute(sql, [files]).fetchall()} if files else set()
    zero = [str(p) for p in Path(out).glob("test_cases/dt=*/part-0.parquet") if rank.get(kind, 2) < 2]  # its test runs
    held = {t for (t,) in duckdb.read_parquet(zero).project("test_run_id").fetchall()} - {None} if zero else set()
    jobs = {r.get("job_id") for rows in tables.values() for r in rows} - {None}  # the hangar jobs its rows are of
    if trial := min((r for p, r, j in found if j in jobs and p.startswith("part-experiment-")), default=None):
        return typer.secho(f"{unit}: skipped, experiment trial {trial} holds its job -> {out}", fg="yellow", err=True)
    if kind == "experiment" and (won := {r for p, r, j in found if p == "part-0" and j in jobs}):
        fs, tests = fsspec.filesystem("file"), {r["test_run_id"] for r in tables["test_cases"]} - {None}
        cut = {r for p, r, j in found if j in {x.get("job_id") for x in tables["runs"] if x.get("truncated")}}
        for name in ("runs", "grades", "spans", "events"):  # KAN-636, KAN-638, as the compactor; cut: spans stay
            compact.sweep(fs, out, won - cut if name in ("spans", "events") else won, table=name, parts=("part-0.",))
        compact.sweep(fs, out, won, table="test_cases", parts=("part-0.",),  # of their test runs, those it has
                      keep=lambda row: row["test_run_id"] not in tests)
    drop = {r for p, r, j in found if rank[p.split("-")[1]] > rank[kind] or (j in jobs and kind == "experiment")}
    ids = drop | {r["run_id"] for rows in tables.values() for r in rows}  # every table's: a run's rows move together
    tables = {name: [r for r in rows if r["run_id"] not in drop and r.get("test_run_id") not in held]
              for name, rows in tables.items()}
    parts = ["part-" + re.sub(r"[^A-Za-z0-9._-]", "_", u) for u in (unit, *legacy)]
    parts += sorted({p for p, r, _ in found if r in ids and rank[p.split("-")[1]] < rank[kind]})  # they lose rows
    for name, rows in tables.items():
        for i, part in enumerate(dict.fromkeys(parts)):  # another part keeps its other rows; with none, its files go
            old = schema.read_part(name, out, part)
            if len(kept := [r for r in old if r["run_id"] not in ids]) < len(old) or not i:
                schema.write_partitioned(name, kept + ([] if i else rows), out, part)
    return {name: len(rows) for name, rows in tables.items()}


# --- CLI ---------------------------------------------------------------------------------------------------------

app = typer.Typer(help="Pull hangar runs and experiments into the data plane.", no_args_is_help=True)
OUT = typer.Option(DEFAULT_OUT, "--out", envvar="FLIGHTDECK_DATA_URI", help="Data plane directory.")
HANGAR = typer.Option(None, "--hangar", envvar="HANGAR_URL", help="hangar base URL; token from HANGAR_TOKEN.")
TURN = typer.Option(None, help="Only this turn.")
MANIFEST = typer.Option([], help="A manifest of one of the trace's turns; repeatable.")


def _run(out: str, load: Any, hangar: str | None = "", *legacy: str) -> None:
    """Load one unit's names and rows (`load(base_url, token)`) and merge them into `out` (`write_unit`)."""
    if hangar is None:
        raise typer.BadParameter("pass --hangar or set HANGAR_URL")
    out = os.path.expanduser(out)
    units, tables = load(hangar, os.environ.get("HANGAR_TOKEN"))
    if (counts := write_unit(tables, out, *units, *legacy)) is not None:  # None: skipped, and said why
        typer.echo(f"{units[0]}: " + ", ".join(f"{n} {t}" for t, n in counts.items()) + f" -> {out}")


@app.command("export")
def ingest_export(directory: Path, out: str = OUT) -> None:
    """Ingest the files `hangar experiment export -o DIR` wrote."""
    exp_id = json.loads((directory / "index.json").read_text(encoding="utf-8"))["id"]
    _run(out, lambda *_: ([f"experiment-{exp_id}"], read_export(directory)))


@app.command("experiment")
def ingest_experiment(exp_id: str, hangar: str = HANGAR, out: str = OUT) -> None:
    """Fetch an experiment over REST (raw files kept under <out>/raw/<id>/) and ingest it."""
    raw = Path(os.path.expanduser(out)) / "raw" / exp_id
    _run(out, lambda *auth: ([f"experiment-{exp_id}"], read_export(fetch_experiment(exp_id, *auth, dest=raw))), hangar)


@app.command("job")
def ingest_job(job_id: str, hangar: str = HANGAR, out: str = OUT) -> None:
    """Ingest a job's trace and its turns' manifests over REST."""
    _run(out, lambda url, tok: ([f"job-{job_id}"], fetch_trace("job", job_id, url, tok)[1]), hangar)


@app.command("file")
def ingest_file(trace: Path, manifest: list[Path] = MANIFEST, out: str = OUT) -> None:
    """Ingest a saved job or session trace (`hangar://jobs/<id>/trace`, an offline `hangar.trace/v1` file) without
    hangar: the rows `ingest job` or `ingest session` writes. Without `--manifest`, ids come from the trace."""
    _run(out, lambda *_: read_trace_file(trace, manifest))


@app.command("session")
def ingest_session(name: str, turn: int = TURN, hangar: str = HANGAR, out: str = OUT) -> None:
    """Ingest a session's trace (or one turn's) and the turns' manifests over REST."""
    _run(out, lambda url, tok: fetch_trace("session", name, url, tok, turn), hangar, f"session-{name}")
