"""`flightdeck ingest file` (KAN-312) and the trace attributes the flattener keeps on `runs` (KAN-309).

Every trace here is a synthetic fixture from tests/fixtures/hangar, or built in the test (ADR-0002)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest
from hangar_export import Recorded, export_routes, fixture_export, no_proxy  # noqa: F401  (no_proxy: a fixture)
from hangar_outbox import kv, write_run
from typer.testing import CliRunner

from flightdeck.cli import app
from flightdeck.dataplane import flatten, schema
from flightdeck.dataplane.duck import connect
from flightdeck.dataplane.ingest import write_unit

FIX = Path(__file__).resolve().parent / "fixtures" / "hangar"
DIGESTS = {"hangar.harness.digest": "sha256:" + "a" * 64, "hangar.environment.digest": "sha256:" + "b" * 64}


def tables(root: Path) -> dict[str, list[str]]:
    con = connect(str(root))
    return {t: sorted(map(repr, con.sql(f"select * exclude (dt) from {t}").fetchall())) for t in schema.TABLES}


def ingest(*args: str) -> str:
    result = CliRunner().invoke(app, ["ingest", *args])
    assert result.exit_code == 0, result.output
    return result.output


def spans_of(doc: dict) -> list[dict]:
    return [s for rs in doc["resourceSpans"] for ss in rs["scopeSpans"] for s in ss["spans"]]


def kind(span: dict) -> Any:
    return next((a["value"]["stringValue"] for a in span["attributes"] if a["key"] == "hangar.kind"), None)


def job_trace(tmp_path: Path, **turn_attrs: Any) -> Path:
    """trace_job.json with hangar's digests on its turn span, a failed job (`hangar.job.reason`), cache writes and
    per-call usage on a tool span, as hangar's exporter or an offline import may add them."""
    doc = json.loads((FIX / "trace_job.json").read_text())
    for span in spans_of(doc):
        k = kind(span)
        extra = {**DIGESTS, **turn_attrs} if k == "turn" else {}
        if k == "job":
            span["attributes"] = [a for a in span["attributes"] if a["key"] != "hangar.job.state"]
            extra = {"hangar.job.state": "failed", "hangar.job.reason": "verify failed"}
        if k == "tool.call" and span["name"] == "execute_tool Edit":
            extra = {"gen_ai.usage.input_tokens": 120, "gen_ai.usage.output_tokens": 30}
        span["attributes"] = [a for a in span["attributes"] if a["key"] not in extra] + kv(extra)
    path = tmp_path / "trace_job.json"
    path.write_text(json.dumps(doc))
    return path


@pytest.mark.usefixtures("no_proxy")
def test_ingest_file_writes_the_rows_ingest_job_writes(tmp_path: Path) -> None:
    trace = job_trace(tmp_path, **{"gen_ai.usage.cache_write.input_tokens": 700})
    routes = {"/api/jobs/job-fixture01/trace": trace,
              "/api/jobs/job-fixture01/manifest?turn=1": FIX / "manifest_turn.json"}
    with Recorded(routes) as hangar:
        ingest("job", "job-fixture01", "--hangar", hangar.url, "--out", str(tmp_path / "rest"))
    out = ingest("file", str(trace), "--manifest", str(FIX / "manifest_turn.json"), "--out", str(tmp_path / "file"))
    assert out.startswith("job-job-fixture01: 1 runs")
    assert tables(tmp_path / "file") == tables(tmp_path / "rest")
    assert sorted(p.name for p in (tmp_path / "file").rglob("*.parquet")) == sorted(
        p.name for p in (tmp_path / "rest").rglob("*.parquet"))  # the same unit, so either replaces the other


@pytest.mark.usefixtures("no_proxy")
def test_reingesting_a_file_over_rest_rows_replaces_them_by_run_id(tmp_path: Path) -> None:
    trace, plane = job_trace(tmp_path), str(tmp_path / "plane")
    with Recorded({"/api/jobs/job-fixture01/trace": trace}) as hangar:
        ingest("job", "job-fixture01", "--hangar", hangar.url, "--out", plane)
    ingest("file", str(trace), "--out", plane)
    ingest("file", str(trace), "--out", plane)
    con = connect(plane)
    assert con.sql("select count(*), count(distinct run_id) from runs").fetchone() == (1, 1)
    assert con.sql("select count(*) = count(distinct span_id) from spans").fetchone() == (True,)


@pytest.mark.usefixtures("no_proxy")
def test_a_session_trace_without_a_manifest_matches_rest_session_ingest(tmp_path: Path) -> None:
    trace = FIX / "trace_session_good.json"
    with Recorded({"/api/sessions/dev-a-s1/trace?turn=1": trace}) as hangar:
        ingest("session", "dev-a-s1", "--turn", "1", "--hangar", hangar.url, "--out", str(tmp_path / "rest"))
    assert ingest("file", str(trace), "--out", str(tmp_path / "file")).startswith("session-ses-09a5e19b: 1 runs")
    assert tables(tmp_path / "file") == tables(tmp_path / "rest")


def parts(root: Path) -> set[str]:
    return {f"{p.parent.parent.name}/{p.name}" for p in root.glob("*/dt=*/*.parquet")}


@pytest.mark.usefixtures("no_proxy")
@pytest.mark.parametrize("order", [("session", "file"), ("file", "session")])
def test_a_session_ingested_by_name_and_from_its_file_lands_once(tmp_path: Path, order: tuple[str, str]) -> None:
    """Both name the unit by the trace's `hangar.session.id`, not the name it was fetched by (KAN-312)."""
    trace, plane = FIX / "trace_session_good.json", tmp_path / "plane"
    with Recorded({"/api/sessions/s1/trace?turn=1": trace}) as hangar:
        args = {"session": ["session", "s1", "--turn", "1", "--hangar", hangar.url], "file": ["file", str(trace)]}
        for how in order:
            assert ingest(*args[how], "--out", str(plane)).startswith("session-ses-09a5e19b: 1 runs")
    ingest("file", str(trace), "--out", str(tmp_path / "once"))
    assert {p.split("/")[1] for p in parts(plane)} == {"part-session-ses-09a5e19b.parquet"}
    assert tables(plane) == tables(tmp_path / "once")
    assert connect(str(plane)).sql("select count(*) from runs").fetchone() == (1,)


@pytest.mark.usefixtures("no_proxy")
@pytest.mark.parametrize(("how", "names"), [("session", ["s1", "dev-a-s1"]), ("file", ["s1"])])
def test_re_ingest_drops_a_session_from_the_parts_its_name_wrote_before(tmp_path: Path, how: str,
                                                                        names: list[str]) -> None:
    """A data plane from before the fix holds the session under `part-session-<ref>`: its name (both commands know it
    from the trace) or the ref `ingest session` was given. Re-ingesting leaves one copy, and another session's run."""
    trace, plane, once = FIX / "trace_session_good.json", tmp_path / "plane", tmp_path / "once"
    rows = flatten.flatten_trace(json.loads(trace.read_text()))
    other = {**rows["runs"][0], "run_id": "ses-other/turn/1", "session_id": "ses-other"}
    for name in names:
        write_unit({**rows, "runs": [*rows["runs"], other]}, str(plane), f"session-{name}")
    with Recorded({"/api/sessions/dev-a-s1/trace?turn=1": trace}) as hangar:
        rest = ["session", "dev-a-s1", "--turn", "1", "--hangar", hangar.url]
        ingest(*(rest if how == "session" else ["file", str(trace)]), "--out", str(plane))
    ingest("file", str(trace), "--out", str(once))
    assert parts(plane) == parts(once) | {f"runs/part-session-{name}.parquet" for name in names}
    assert connect(str(plane)).sql("select run_id from runs order by 1").fetchall() == sorted(
        [(rows["runs"][0]["run_id"],)] + [("ses-other/turn/1",)] * len(names))
    got, want = tables(plane), tables(once)
    assert {t: v for t, v in got.items() if t != "runs"} == {t: v for t, v in want.items() if t != "runs"}


def test_a_manifest_that_misses_hangars_schema_warns_and_keeps_going(tmp_path: Path) -> None:
    bad = json.loads((FIX / "manifest_turn.json").read_text())
    bad["warnings"] = "none"  # an array in hangar.manifest/v1
    (tmp_path / "m.json").write_text(json.dumps(bad))
    result = CliRunner().invoke(app, ["ingest", "file", str(FIX / "trace_job.json"), "--manifest",
                                      str(tmp_path / "m.json"), "--out", str(tmp_path / "plane")])
    assert result.exit_code == 0, result.output
    assert "does not match hangar manifest.schema.json" in result.output and "1 manifests" in result.output


def offline_session(turns: int) -> dict:
    """A single-session export with no manifest, job or run ids, as an offline import of a transcript may write."""
    t0, spans = 1_762_000_000 * 10**9, []
    root = {"traceId": "c" * 32, "spanId": "0" * 16, "name": "invoke_workflow hangar.session",
            "startTimeUnixNano": str(t0), "endTimeUnixNano": str(t0 + 10**12),
            "attributes": kv({"hangar.kind": "session", "hangar.harness": "claude-code",
                              "gen_ai.usage.input_tokens": 9, "gen_ai.usage.cache_write.input_tokens": 4})}
    for n in range(1, turns + 1):
        turn = f"{n:016x}"
        spans += [{"traceId": "c" * 32, "spanId": turn, "parentSpanId": "0" * 16, "name": "invoke_agent claude-code",
                   "startTimeUnixNano": str(t0 + n * 10**11), "endTimeUnixNano": str(t0 + n * 10**11 + 10**9),
                   "attributes": kv({"hangar.kind": "turn", "hangar.turn.number": n, "hangar.harness": "claude-code"})},
                  {"traceId": "c" * 32, "spanId": f"{n:08x}" + "f" * 8, "parentSpanId": turn,
                   "name": "execute_tool Bash",
                   "startTimeUnixNano": str(t0 + n * 10**11 + 1), "endTimeUnixNano": str(t0 + n * 10**11 + 2),
                   "attributes": kv({"hangar.kind": "tool.call", "gen_ai.tool.name": "Bash", "hangar.seq": n})}]
    res = kv({"hangar.trace.schema": "hangar.trace/v1", "hangar.session.id": "ses-offline1"})
    return {"resourceSpans": [{"resource": {"attributes": res}, "scopeSpans": [{"spans": [root, *spans]}]}]}


def test_an_offline_session_export_lands_as_runs_keyed_by_hangars_turn_key(tmp_path: Path) -> None:
    (tmp_path / "t.json").write_text(json.dumps(offline_session(2)))
    assert ingest("file", str(tmp_path / "t.json"), "--out", str(tmp_path / "plane")).startswith(
        "session-ses-offline1: 2 runs")
    con = connect(str(tmp_path / "plane"))
    assert con.sql("select run_id, source, session_id, turn from runs order by turn").fetchall() == [
        ("ses-offline1/turn/1", "session", "ses-offline1", 1), ("ses-offline1/turn/2", "session", "ses-offline1", 2)]
    assert con.sql("select run_id, count(*) from spans group by 1 order by 1").fetchall() == [
        ("ses-offline1", 1), ("ses-offline1/turn/1", 2), ("ses-offline1/turn/2", 2)]


def test_a_trace_without_turns_is_one_run_from_its_root_span() -> None:
    (run,) = flatten.flatten_trace(offline_session(0))["runs"]
    assert (run["run_id"], run["source"], run["harness"]) == ("ses-offline1", "session", "claude-code")
    assert run["turn"] is None
    assert (run["input_tokens"], run["cache_write_tokens"]) == (9, 4)


# --- KAN-309 -----------------------------------------------------------------------------------------------------


def test_a_job_trace_fills_digests_job_state_and_cache_write_tokens(tmp_path: Path) -> None:
    trace = job_trace(tmp_path, **{"gen_ai.usage.cache_write.input_tokens": 700})
    rows = flatten.flatten_trace(json.loads(trace.read_text()))
    (run,) = rows["runs"]
    assert (run["harness_digest"], run["environment_digest"]) == tuple(DIGESTS.values())
    assert (run["job_state"], run["job_reason"], run["cache_write_tokens"]) == ("failed", "verify failed", 700)
    edit = next(s for s in rows["spans"] if s["name"] == "execute_tool Edit")  # per-call usage stays for later
    assert json.loads(edit["attrs"])["gen_ai.usage.input_tokens"] == 120
    assert schema.to_table("runs", rows["runs"]).column("cache_write_tokens").to_pylist() == [700]


def test_the_outbox_wins_over_the_trace_where_both_have_a_value(tmp_path: Path) -> None:
    src, out = tmp_path / "outbox", tmp_path / "plane"
    d = write_run(src, "2026-11-03", "ses-1", "run-00000001", job="job-7", harness_digest="sha256:outbox",
                  job_reason=None, usage={"input_tokens": 10, "output_tokens": 5, "cache_write_tokens": 33})
    doc = json.loads((d / "trace.otlp.json").read_text())
    turn = next(s for s in spans_of(doc) if kind(s) == "turn")
    turn["attributes"] += kv({"hangar.harness.digest": "sha256:trace", "hangar.environment.digest": "sha256:env",
                              "gen_ai.usage.cache_write.input_tokens": 99})
    (d / "trace.otlp.json").write_text(json.dumps(doc))
    CliRunner().invoke(app, ["compact", "--date", "2026-11-03", "--lookback", "0", "--input", str(src), "--out",
                             str(out)], catch_exceptions=False)
    con = connect(str(out))
    rows = con.sql("select harness_digest, environment_digest, cache_write_tokens, job_state from runs").fetchall()
    assert rows == [("sha256:outbox", "sha256:env", 33, "delivering")]


@pytest.mark.parametrize("name", ["trace_session_good.json", "trace_semver.json"])
def test_older_traces_without_the_new_attributes_leave_them_null(name: str) -> None:
    for run in flatten.flatten_trace(json.loads((FIX / name).read_text()))["runs"]:
        assert run["harness_digest"] is None and run["cache_write_tokens"] in (None, 0)


# --- KAN-632 -----------------------------------------------------------------------------------------------------


def main_session(tmp_path: Path) -> Path:
    """trace_job.json's main session as hangar's `session_export` writes it: a `session` root over the same turn (same
    `hangar.run.id`), `hangar.job.id` on the resource, no job events, and the turn's in-turn test run on the turn."""
    doc = json.loads((FIX / "trace_job.json").read_text())
    rs = doc["resourceSpans"][0]
    job = next(s for s in spans_of(doc) if kind(s) == "job")
    test_run = next(e for e in job["events"] if e["name"] == "test.run")
    res = {a["key"]: a for a in rs["resource"]["attributes"]} | {
        a["key"]: a for a in kv({"hangar.export.scope": "session", "hangar.session.name": "main"})}
    rs["resource"]["attributes"] = list(res.values())
    for span in spans_of(doc):
        if span is job:
            span.update(spanId="5e55" * 4, name="invoke_workflow hangar.session", events=[],
                        attributes=kv({"hangar.kind": "session", "hangar.environment": "plain"}))
        elif span.get("parentSpanId") == job["spanId"] or kind(span) == "turn":
            span["parentSpanId"] = "5e55" * 4
            span["events"] = [*span.get("events", []), test_run]
    path = tmp_path / "trace_session_main.json"
    path.write_text(json.dumps(doc))
    return path


@pytest.mark.usefixtures("no_proxy")
@pytest.mark.parametrize("how", ["rest", "file"])
@pytest.mark.parametrize("order", [("job", "session"), ("session", "job")])
def test_a_job_and_its_main_session_store_each_run_once(tmp_path: Path, how: str, order: tuple[str, str]) -> None:
    """The job's copy wins in either order (its runs carry the job's state, verify and PR); another session's part
    stays as it was."""
    job, session, other = FIX / "trace_job.json", main_session(tmp_path), FIX / "trace_session_good.json"
    manifest = FIX / "manifest_turn.json"
    routes = {"/api/jobs/job-fixture01/trace": job, "/api/jobs/job-fixture01/manifest?turn=1": manifest,
              "/api/sessions/main/trace": session, "/api/sessions/main/manifest?turn=1": manifest,
              "/api/sessions/s1/trace": other}
    plane, want = str(tmp_path / "plane"), str(tmp_path / "want")
    with Recorded(routes) as hangar:
        args = {"job": ["job", "job-fixture01"], "session": ["session", "main"], "other": ["session", "s1"]}
        args = {k: [*v, "--hangar", hangar.url] for k, v in args.items()}
        if how == "file":
            args = {"job": ["file", str(job), "--manifest", str(manifest)],
                    "session": ["file", str(session), "--manifest", str(manifest)], "other": ["file", str(other)]}
        for what in ("other", *order):
            ingest(*args[what], "--out", plane)
        for what in ("other", "job"):
            ingest(*args[what], "--out", want)
    assert tables(Path(plane)) == tables(Path(want))
    assert {p.split("/")[1] for p in parts(Path(plane))} == {"part-job-job-fixture01.parquet",
                                                             "part-session-ses-09a5e19b.parquet"}
    for t in schema.TABLES:  # every run's rows sit in one part, and the main session's part is gone
        job_ids, other_ids, main_ids = ({r["run_id"] for r in schema.read_part(t, plane, f"part-{u}")}
                                        for u in ("job-job-fixture01", "session-ses-09a5e19b", "session-ses-fixture01"))
        assert not job_ids & other_ids and not main_ids, t
    con = connect(plane)
    assert con.sql("select run_id, source, job_state, pr_url is not null from runs order by 1").fetchall() == [
        ("run-1", "session", None, False), ("run-j1", "job", "succeeded", True)]


def test_a_session_alone_keeps_its_rows_and_its_job_s_runs_lack_the_job_s_state(tmp_path: Path) -> None:
    out = ingest("file", str(main_session(tmp_path)), "--out", str(tmp_path / "plane"))
    assert out.startswith("session-ses-fixture01: 1 runs")
    con = connect(str(tmp_path / "plane"))
    assert con.sql("select run_id, job_state, verify_passed from runs").fetchall() == [("run-j1", None, None)]
    assert con.sql("select count(*) from test_cases where run_id = 'run-j1'").fetchone() == (1,)


def test_a_write_reads_other_units_parts_whole_only_where_they_lose_rows(tmp_path: Path,
                                                                         monkeypatch: pytest.MonkeyPatch) -> None:
    """KAN-633: other units' parts are checked by `run_id` alone. A session overlapping no job reads no job part
    whole, and a job reads and rewrites only the session parts that hold one of its runs."""
    def unit(source: str, *runs: str) -> dict[str, list[flatten.Row]]:
        return {"runs": [{"run_id": r, "source": source, "dt": "2026-10-17"} for r in runs],
                "spans": [{"run_id": r, "source": source, "dt": f"2026-10-1{i}", "span_id": f"{r}.{i}"}
                          for r in runs for i in (7, 8)]}

    plane = str(tmp_path / "plane")
    for name, source, runs in (("job-j", "job", ["j1"]), ("session-s1", "session", ["s1"]),
                               ("session-s2", "session", ["s2", "m1"])):
        write_unit(unit(source, *runs), plane, name)
    read, wrote = [], []
    real_read, real_write = schema.read_part, schema.write_partitioned
    monkeypatch.setattr(schema, "read_part", lambda name, root, part: read.append(part) or real_read(name, root, part))
    monkeypatch.setattr(schema, "write_partitioned", lambda name, rows, root, part: wrote.append(part)
                        or real_write(name, rows, root, part))
    write_unit(unit("session", "s3"), plane, "session-ses-s3", "session-s3")
    assert (set(read), set(wrote)) == ({"part-session-ses-s3", "part-session-s3"}, {"part-session-ses-s3"})
    del read[:], wrote[:]
    write_unit(unit("job", "m1"), plane, "job-m")
    assert set(read) == set(wrote) == {"part-job-m", "part-session-s2"}
    assert {r["run_id"] for r in real_read("spans", plane, "part-session-s2")} == {"s2"}
    assert {r["run_id"] for r in real_read("runs", plane, "part-session-s1")} == {"s1"}


def test_the_ingest_benchmark_runs_on_a_small_plane(capsys: pytest.CaptureFixture[str]) -> None:
    """scripts/bench_ingest.py (KAN-633) at a size that takes a second, so it keeps working."""
    spec = importlib.util.spec_from_file_location("bench_ingest", FIX.parents[2] / "scripts" / "bench_ingest.py")
    assert spec and spec.loader
    spec.loader.exec_module(bench := importlib.util.module_from_spec(spec))
    assert bench.main(["--units", "6", "--days", "2", "--runs", "1", "--spans", "1", "--repeat", "1"]) == 0
    out = capsys.readouterr().out
    assert "ingest job " in out and "ingest session " in out, out


# --- KAN-634 -----------------------------------------------------------------------------------------------------

TRIAL = "t01/control/1"  # run as trace_job.json's job in `trial_export`


@pytest.fixture(scope="module")
def trial_export(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The fixture experiment, with trial t01/control/1's hangar job set to trace_job.json's `job-fixture01`."""
    d = tmp_path_factory.mktemp("export")
    index = fixture_export.build(d)
    next(t for t in index["trials"] if t["key"] == TRIAL)["job"] = "job-fixture01"
    (d / "index.json").write_text(json.dumps(index))
    return d


def files_of(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*.parquet"))}


@pytest.mark.usefixtures("no_proxy")
@pytest.mark.parametrize("how", ["rest", "file"])
@pytest.mark.parametrize("order", [("experiment", "job"), ("job", "experiment"), ("experiment", "session"),
                                   ("session", "experiment")])
def test_an_experiment_trial_and_its_job_or_session_are_stored_once(tmp_path: Path, trial_export: Path, how: str,
                                                                     order: tuple[str, str]) -> None:
    """The experiment owns its trials' jobs: in either order only its copy stays, with the grades and trial key. A
    job or main session ingested after it writes nothing and says so; one ingested before leaves no part behind."""
    job, session, manifest = FIX / "trace_job.json", main_session(tmp_path), FIX / "manifest_turn.json"
    routes = {**export_routes(trial_export), "/api/jobs/job-fixture01/trace": job,
              "/api/jobs/job-fixture01/manifest?turn=1": manifest, "/api/sessions/main/trace": session}
    plane, want = tmp_path / "plane", tmp_path / "want"
    with Recorded(routes) as hangar:
        args = {"experiment": ["experiment", fixture_export.EXP], "job": ["job", "job-fixture01"],
                "session": ["session", "main"]}
        args = {k: [*v, "--hangar", hangar.url] for k, v in args.items()}
        if how == "file":
            args = {"experiment": ["export", str(trial_export)], "job": ["file", str(job), "--manifest", str(manifest)],
                    "session": ["file", str(session)]}
        for what in ("other", *order):
            if what == "other":  # a session of no job stays as it was
                ingest("file", str(FIX / "trace_session_good.json"), "--out", str(plane))
                continue
            before = files_of(plane)
            out = ingest(*args[what], "--out", str(plane))
            if what != "experiment" and order[0] == "experiment":
                assert out.strip() == (f"{'job-job-fixture01' if what == 'job' else 'session-ses-fixture01'}: skipped, "
                                       f"experiment trial {fixture_export.EXP}/{TRIAL} holds its job -> {plane}")
                assert files_of(plane) == before  # nothing written
        ingest("file", str(FIX / "trace_session_good.json"), "--out", str(want))
        ingest(*args["experiment"], "--out", str(want))
    assert tables(plane) == tables(want)
    assert {p.split("/")[1] for p in parts(plane)} == {f"part-experiment-{fixture_export.EXP}.parquet",
                                                       "part-session-ses-09a5e19b.parquet"}
    con = connect(str(plane))
    assert con.sql("select run_id, source, trial_key from runs where job_id = 'job-fixture01'").fetchall() == [
        (f"{fixture_export.EXP}/{TRIAL}", "experiment", TRIAL)]
    assert con.sql("select count(*) from spans where job_id = 'job-fixture01' and source != 'experiment'").fetchone() \
        == (0,)


@pytest.mark.parametrize("order", [("experiment", "job"), ("job", "experiment")])
def test_a_job_that_is_no_trial_is_stored_beside_an_experiment(tmp_path: Path, trial_export: Path,
                                                               order: tuple[str, str]) -> None:
    doc = json.loads((FIX / "trace_job.json").read_text())
    res = doc["resourceSpans"][0]["resource"]
    res["attributes"] = [a for a in res["attributes"] if a["key"] != "hangar.job.id"] + kv({"hangar.job.id": "job-x"})
    (job := tmp_path / "job.json").write_text(json.dumps(doc))
    plane, args = tmp_path / "plane", {"experiment": ["export", str(trial_export)], "job": ["file", str(job)]}
    for what in order:
        assert "skipped" not in ingest(*args[what], "--out", str(plane))
    assert "runs/part-job-job-x.parquet" in parts(plane)
    con = connect(str(plane))
    assert con.sql("select source, count(*) from runs group by 1 order by 1").fetchall() == [
        ("experiment", len(json.loads((trial_export / "index.json").read_text())["trials"])), ("job", 1)]


# --- KAN-635 -----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("unit", ["job", "session"])
def test_a_run_in_the_outbox_and_ingested_is_stored_once_the_compactor_s(tmp_path: Path, unit: str) -> None:
    """The compactor's copy wins in either order: its `part-0` holds the run's rows in every table. The rows of the
    job itself (`run_id` = job id), which the outbox has no copy of, stay in ingest's part, as does another session."""
    src, day, manifest = tmp_path / "outbox", "2026-11-03", str(FIX / "manifest_turn.json")
    write_run(src, day, "ses-fixture01", "run-j1", job="job-fixture01", test_run_id="tr-verify1")  # its after-turn
    write_run(src, day, "ses-2", "run-00000002", job="job-8")
    trace = str(FIX / "trace_job.json" if unit == "job" else main_session(tmp_path))
    args = {"compact": ["compact", "--date", day, "--lookback", "0", "--input", str(src)],
            unit: ["ingest", "file", trace, "--manifest", manifest]}
    args["rebuild"] = [*args["compact"], "--rebuild"]
    got = {}
    for order in (("compact", unit), (unit, "compact")):
        plane = str(tmp_path / "-".join(order))
        ingest("file", str(FIX / "trace_session_good.json"), "--out", plane)  # a session the outbox doesn't have
        for what in (*order, "compact", "rebuild"):  # unchanged, then rebuilt: neither changes a row
            result = CliRunner().invoke(app, [*args[what], "--out", plane])
            assert result.exit_code == 0, result.output
        got[order] = tables(Path(plane))
        con = connect(plane)
        assert con.sql("select run_id, source, cost_usd from runs order by 1").fetchall() == [
            ("run-00000002", "job", 1.5), ("run-1", "session", None), ("run-j1", "job", 1.5)]
        part = f"part-{unit}-{'job-fixture01' if unit == 'job' else 'ses-fixture01'}"
        assert {t for t in schema.TABLES if "run-j1" in {r["run_id"] for r in schema.read_part(t, plane, "part-0")}} \
            == {"runs", "spans", "test_cases", "manifests"}  # the outbox's: its trace has no span events
        for t in schema.TABLES:
            assert {r["run_id"] for r in schema.read_part(t, plane, part)} <= {"job-fixture01"}, t
        assert con.sql("select count(*) from spans where run_id = 'job-fixture01'").fetchone() == (1,)
        # KAN-637: the job's verify run (its test.run and test.case) is the outbox's tests.json copy, stored once
        assert con.sql("select test_run_id, run_id, count(*) from test_cases group by all order by 1").fetchall() == [
            *[("tr-agent1", "job-fixture01", 1)] * (unit == "job"), ("tr-verify1", "run-j1", 1),
            ("tr1", "run-00000002", 1)]
    assert got[("compact", unit)] == got[(unit, "compact")]


# --- KAN-637 -----------------------------------------------------------------------------------------------------


def test_a_job_or_session_skips_the_test_runs_part_0_holds_by_test_run_id(tmp_path: Path) -> None:
    """A job's or session's test rows whose `test_run_id` the compactor's `part-0` holds are dropped; a row without
    one, another test run and every other table stay. An experiment keeps them all."""
    plane, day = str(tmp_path / "plane"), "2026-11-03"
    schema.write_partitioned("test_cases", [{"run_id": "run-1", "source": "job", "dt": day, "test_run_id": t}
                                            for t in ("tr-a", None)], plane, "part-0")
    for unit in ("job-j", "session-s", "experiment-e"):
        rows = {"runs": [{"run_id": unit, "source": "job", "dt": day}],
                "test_cases": [{"run_id": unit, "source": "job", "dt": day, "test_run_id": t, "case_name": c}
                               for t, c in (("tr-a", None), ("tr-a", "test_x"), (None, None), ("tr-b", None))]}
        counts = write_unit(rows, plane, unit)
        kept = sorted(str(r["test_run_id"]) for r in schema.read_part("test_cases", plane, f"part-{unit}"))
        want = ["None", "tr-a", "tr-a", "tr-b"] if unit.startswith("experiment") else ["None", "tr-b"]
        assert (counts, kept) == ({"runs": 1, "test_cases": len(want)}, want), unit
        assert [r["run_id"] for r in schema.read_part("runs", plane, f"part-{unit}")] == [unit]


# --- KAN-636 -----------------------------------------------------------------------------------------------------

JUDGED = {"t05/candidate/2": "drift", "t08/control/1": "task_invalid", "t03/candidate/3": "excluded",
          "t02/control/1": "contaminated"}  # trials whose outbox turn the compactor also has, and their judgment


@pytest.mark.parametrize("order", [("compact", "experiment"), ("experiment", "compact")])
def test_a_trial_compacted_and_ingested_as_an_experiment_keeps_the_experiment_s_rows(
        tmp_path: Path, order: tuple[str, str]) -> None:
    """In either order, and after an unchanged re-run and a rebuild, a trial's turn counts once in `runs`, `grades`,
    `spans`, `events` and `test_cases`: the experiment's rows, with the judgments the outbox lacks (KAN-636, KAN-638).
    A test run its trace lacks (run-t1's) stays in `part-0`, as do the spans and events of a trial whose trace hangar
    truncated (run-cut's, t07/control/1), though its runs and grades are the experiment's; a compacted job that is no
    trial keeps its rows."""
    index = fixture_export.build(export := tmp_path / "export")
    trials = {t["key"]: t for t in index["trials"] if t["attempt"] == 1}
    trials["t02/control/1"]["contaminated"] = True
    (export / "index.json").write_text(json.dumps(index))
    day, box, plain = "2026-11-03", tmp_path / "outbox", tmp_path / "plain"
    for n, key in enumerate(JUDGED, 1):
        job = trials[key]["job"]
        tr = "tr-t1" if n == 1 else "tr-verify1"  # the trial trace's after-turn check (scripts/fixture_export.py)
        write_run(box, day, f"ses-{job}", f"run-t{n}", grade=True, test_run_id=tr, job=job, source="experiment",
                  steers={"n": 1, "by_class": {}})  # a steer: an `events` row
    cut = trials["t07/control/1"]["job"]  # its trace.json is marked truncated
    write_run(box, day, f"ses-{cut}", "run-cut", grade=True, test_run_id="tr-verify1", job=cut, source="experiment",
              steers={"n": 1, "by_class": {}})
    for root in (box, plain):
        write_run(root, day, "ses-8", "run-plain", grade=True, test_run_id="tr-plain", job="job-8")
    compact_args = ["compact", "--date", day, "--lookback", "0", "--input", str(box)]
    args = {"compact": compact_args, "experiment": ["ingest", "export", str(export)],
            "rebuild": [*compact_args, "--rebuild"]}
    args["plain"] = [*compact_args[:-1], str(plain)]
    plane, want = tmp_path / "plane", tmp_path / "want"
    for i, (what, out) in enumerate([("experiment", want), ("plain", want), *((w, plane) for w in order),
                                     ("compact", plane), ("rebuild", plane)]):
        result = CliRunner().invoke(app, [*args[what], "--out", str(out)])
        assert result.exit_code == 0, result.output
        if i >= 3:  # each half on its own (the second unit's write), then neither re-run changes a row
            got, expect, same = tables(plane), tables(want), ("runs", "grades", "spans", "events")
            kept = {t: [r for r in got[t] if "'run-cut'" in r] for t in same}  # the truncated trial's part-0 rows
            assert {t: len(rows) for t, rows in kept.items()} == {"runs": 0, "grades": 0, "spans": 2, "events": 1}, what
            assert {t: [r for r in got[t] if r not in kept[t]] for t in same} == {t: expect[t] for t in same}, what
            assert [r for r in got["test_cases"] if r not in expect["test_cases"]] == [
                r for r in got["test_cases"] if "'run-t1'" in r and "'tr-t1'" in r], what  # once, and nothing else
    con = connect(str(plane))
    jobs = [trials[k]["job"] for k in JUDGED]
    q = ("select trial_key, source, contaminated, len(drift) > 0, excluded, task_invalid, grade_trust from runs "
         f"where job_id in ({', '.join('?' * len(jobs))}) order by 1")
    assert con.execute(q, jobs).fetchall() == sorted(
        (k, "experiment", JUDGED[k] == "contaminated", JUDGED[k] == "drift", JUDGED[k] == "excluded",
         JUDGED[k] == "task_invalid", "isolated") for k in JUDGED)
    assert con.sql("select run_id from runs where source != 'experiment'").fetchall() == [("run-plain",)]
    assert con.sql("select run_id from grades where source != 'experiment'").fetchall() == [("run-plain",)]
    for t, want_rows in (("spans", [("run-cut", 2), ("run-plain", 2)]), ("events", [("run-cut", 1)])):
        assert con.sql(f"select run_id, count(*) from {t} where run_id like 'run-%' group by 1 order by 1").fetchall() \
            == want_rows
    assert con.sql("select run_id, test_run_id from test_cases where run_id like 'run-%' order by 1").fetchall() == [
        ("run-plain", "tr-plain"), ("run-t1", "tr-t1")]
    assert con.sql("select count(*) from (select run_id, test_run_id, case_name from test_cases group by all "
                   "having count(*) > 1)").fetchone() == (0,)
    assert con.sql("select count(*) from spans group by run_id, span_id order by 1 desc limit 1").fetchone() == (1,)
