"""The compactor (#5): a synthetic outbox tree in, all six tables out, idempotent, late runs and deletions handled."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import fsspec
import jsonschema
import pyarrow.parquet as pq
import pytest
from hangar_outbox import run_doc, write_event, write_run
from typer.testing import CliRunner

from flightdeck.cli import app
from flightdeck.dataplane import compact, schema
from flightdeck.dataplane.duck import connect

DAY, NEXT = "2026-11-03", "2026-11-04"
SRC = Path(__file__).resolve().parent.parent / "src" / "flightdeck" / "dataplane"


def outbox(root: Path) -> Path:
    write_run(root, DAY, "ses-1", "run-00000001", job="job-7", grade=True, steers={"n": 1, "by_class": {}})
    write_run(root, DAY, "ses-2", "run-00000002", job="job-8", untrusted=True)
    write_run(root, DAY, "ses-3", "run-00000003", complete=False)  # still arriving
    write_event(root, DAY, "job-7", "pr.merge", by="bob", green_to_merge_seconds=3600)
    return root


def files(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def compact_cli(*args: str) -> str:
    result = CliRunner().invoke(app, ["compact", *args])
    assert result.exit_code == 0, result.output
    return result.output


def test_synthetic_run_json_matches_hangars_schema() -> None:
    doc = json.loads((SRC / "hangar_schemas" / "run.schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(run_doc("ses-1", "run-00000001", DAY, job="job-7"), doc)


def test_compact_fills_all_six_tables_and_a_rerun_is_byte_identical(tmp_path: Path) -> None:
    src, out = outbox(tmp_path / "outbox"), tmp_path / "plane"
    compact_cli("--date", DAY, "--lookback", "0", "--input", f"file://{src}", "--out", str(out))
    con = connect(str(out))
    for t in schema.TABLES:
        assert con.sql(f"select count(*) from {t}").fetchone()[0] > 0, t  # type: ignore[index]
    runs = con.sql("select run_id, job_id, source, cost_usd, untrusted, steers, dt::varchar from runs order by 1")
    assert runs.fetchall() == [("run-00000001", "job-7", "job", 1.5, False, 1, DAY),
                               ("run-00000002", "job-8", "job", 1.5, True, 0, DAY)]
    assert con.sql("select count(distinct run_id) from spans").fetchone() == (2,)
    assert con.sql("select tool_output from spans where tool_name = 'Bash' limit 1").fetchone() == ("token ***",)
    assert con.sql("select kind, green_to_merge_seconds from job_events").fetchall() == [("pr.merge", 3600.0)]
    assert con.sql("select count(*), any_value(trusted) from test_cases").fetchone() == (2, True)
    record = json.loads((out / "_compactor" / f"{DAY}.json").read_text())
    assert all(o["sha256"] for k, o in record["objects"].items() if k.endswith(".json"))
    assert not any("run-00000003" in k for k in record["objects"])

    before = files(out)
    assert "unchanged" in compact_cli("--date", DAY, "--lookback", "0", "--input", str(src), "--out", str(out))
    compact_cli("--date", DAY, "--lookback", "0", "--rebuild", "--input", str(src), "--out", str(out))
    assert files(out) == before
    assert not list(out.rglob("*.tmp"))


def test_incomplete_run_is_picked_up_the_next_night_by_lookback(tmp_path: Path) -> None:
    src, out = outbox(tmp_path / "outbox"), str(tmp_path / "plane")
    compact.compact_date(str(src), out, DAY)
    write_run(src, DAY, "ses-3", "run-00000003", job="job-9")  # run.json lands after the night's compaction
    output = compact_cli("--date", NEXT, "--input", str(src), "--out", out)  # lookback 3 covers DAY
    assert f"{DAY}: " in output and "3 runs" in output
    assert connect(out).sql("select count(*) from runs").fetchone() == (3,)


def test_deleted_run_disappears_after_rebuild(tmp_path: Path) -> None:
    src, out = outbox(tmp_path / "outbox"), str(tmp_path / "plane")
    compact.compact_date(str(src), out, DAY)
    for p in sorted((src / "v1" / "runs" / DAY / "ses-2.run-00000002").iterdir()):
        p.unlink()
    (src / "v1" / "_deletions").mkdir()
    (src / "v1" / "_deletions" / "req-1.json").write_text(json.dumps({"runs": ["run-00000001"]}))
    compact_cli("--date", DAY, "--lookback", "0", "--rebuild", "--input", str(src), "--out", out)
    con = connect(out)
    assert con.sql("select count(*) from runs").fetchone() == (0,)
    assert con.sql("select count(*) from spans").fetchone() == (0,)


def test_compacts_through_fsspec_memory_filesystem(tmp_path: Path) -> None:
    src = outbox(tmp_path / "outbox")
    mem = fsspec.filesystem("memory")
    for p in src.rglob("*"):
        if p.is_file():
            mem.pipe_file(f"/box/{p.relative_to(src)}", p.read_bytes())
    counts = compact.compact_date("memory://box", "memory://plane", DAY)
    assert counts and counts["runs"] == 2 and counts["job_events"] == 1
    assert mem.exists(f"/plane/runs/dt={DAY}/part-0.parquet") and not mem.glob("/plane/**/*.tmp")


def test_through_fsspec_its_runs_leave_ingest_s_job_and_session_parts_of_any_day(tmp_path: Path) -> None:
    """KAN-635, as on a bucket: ingest's parts lose the runs the compactor writes, a part left empty goes, and an
    experiment's part is left alone."""
    src, local, mem, box = outbox(tmp_path / "outbox"), tmp_path / "plane", fsspec.filesystem("memory"), tmp_path.name
    for rid in ("run-00000001", "run-x"):
        schema.write_partitioned("runs", [{"run_id": rid, "source": "job", "dt": "2026-11-02"}], str(local),
                                 f"part-{'job-job-7' if rid == 'run-x' else 'session-ses-1'}")
    schema.write_partitioned("spans", [{"run_id": "run-00000001", "source": "job", "dt": NEXT}], str(local),
                             "part-job-job-7")
    schema.write_partitioned("runs", [{"run_id": "run-00000002", "source": "experiment", "dt": DAY}], str(local),
                             "part-experiment-e")
    for root, at in ((src, "box"), (local, "plane")):
        for p in root.rglob("*"):
            if p.is_file():
                mem.pipe_file(f"/{box}-{at}/{p.relative_to(root)}", p.read_bytes())
    compact.compact_date(f"memory://{box}-box", f"memory://{box}-plane", DAY)
    parts = {p.removeprefix(f"/{box}-plane/"): {r["run_id"] for r in pq.read_table(mem.open(p)).to_pylist()}
             for p in mem.glob(f"/{box}-plane/*/dt=*/part-*-*.parquet")}
    assert parts == {"runs/dt=2026-11-02/part-job-job-7.parquet": {"run-x"},
                     f"runs/dt={DAY}/part-experiment-e.parquet": {"run-00000002"}}
    for at in ("box", "plane"):
        mem.rm(f"/{box}-{at}", recursive=True)


def test_through_fsspec_its_test_runs_leave_ingest_s_job_and_session_parts(tmp_path: Path) -> None:
    """KAN-637: a job's own test rows (`run_id` = job id) lose the test runs the compactor wrote, by `test_run_id`;
    a row without one, another test run and an experiment's copy stay."""
    src, local, mem, box = outbox(tmp_path / "outbox"), tmp_path / "plane", fsspec.filesystem("memory"), tmp_path.name
    for part, tests in (("part-job-job-7", ["tr1", None, "tr-other"]), ("part-session-ses-9", ["tr1"]),
                        ("part-experiment-e", ["tr1"])):
        schema.write_partitioned("test_cases", [{"run_id": part[5:], "source": "job", "dt": NEXT, "test_run_id": t}
                                                for t in tests], str(local), part)
    for root, at in ((src, "box"), (local, "plane")):
        for p in root.rglob("*"):
            if p.is_file():
                mem.pipe_file(f"/{box}-{at}/{p.relative_to(root)}", p.read_bytes())
    compact.compact_date(f"memory://{box}-box", f"memory://{box}-plane", DAY)
    parts = {p.rsplit("/", 1)[1]: sorted(map(str, pq.read_table(mem.open(p))["test_run_id"].to_pylist()))
             for p in mem.glob(f"/{box}-plane/test_cases/dt=*/part-*-*.parquet")}
    assert parts == {"part-job-job-7.parquet": ["None", "tr-other"], "part-experiment-e.parquet": ["tr1"]}
    assert sorted(pq.read_table(mem.open(f"/{box}-plane/test_cases/dt={DAY}/part-0.parquet"))["test_run_id"]
                  .to_pylist()) == ["tr1", "tr1"]  # the outbox's: one per run
    for at in ("box", "plane"):
        mem.rm(f"/{box}-{at}", recursive=True)


@pytest.mark.parametrize("has", [["tr1"], []])
def test_through_fsspec_an_experiment_s_trial_keeps_the_experiment_s_rows(tmp_path: Path, has: list[str]) -> None:
    """KAN-636, KAN-638: a turn of a job an experiment part holds as a trial leaves part-0's `runs`, `grades`, `spans`
    and `events`, and the test runs the experiment's trace has (`has`), by `test_run_id`; one it lacks stays, as do
    its manifest, another job's turn (the same test run id: no trial's) and the experiment's part."""
    src, local, mem, box = outbox(tmp_path / "outbox"), tmp_path / "plane", fsspec.filesystem("memory"), tmp_path.name
    schema.write_partitioned("runs", [{"run_id": "e/t/a/1", "source": "experiment", "dt": NEXT, "job_id": "job-7"}],
                             str(local), "part-experiment-e")
    schema.write_partitioned("test_cases", [{"run_id": "e/t/a/1", "source": "experiment", "dt": NEXT, "test_run_id": t}
                                            for t in has], str(local), "part-experiment-e")
    for root, at in ((src, "box"), (local, "plane")):
        for p in root.rglob("*"):
            if p.is_file():
                mem.pipe_file(f"/{box}-{at}/{p.relative_to(root)}", p.read_bytes())
    counts = compact.compact_date(f"memory://{box}-box", f"memory://{box}-plane", DAY)
    assert counts and (counts["runs"], counts["grades"], counts["spans"], counts["events"]) == (1, 0, 2, 0)
    ids = {t: sorted(set(pq.read_table(mem.open(p))["run_id"].to_pylist()))
           for t in schema.TABLES if mem.exists(p := f"/{box}-plane/{t}/dt={DAY}/part-0.parquet")}
    both = ["run-00000001", "run-00000002"]  # the trial's turn, then job-8's; their shared manifest is kept once
    assert ids == {"runs": both[1:], "spans": both[1:], "test_cases": both[1:] if has else both, "manifests": both[1:]}
    assert pq.read_table(mem.open(f"/{box}-plane/runs/dt={NEXT}/part-experiment-e.parquet"))["run_id"].to_pylist() \
        == ["e/t/a/1"]
    for at in ("box", "plane"):
        mem.rm(f"/{box}-{at}", recursive=True)


def test_compactor_needs_no_hangar_endpoint() -> None:
    tree = ast.parse((SRC / "compact.py").read_text(encoding="utf-8"))
    names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    names |= {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    http = {"urllib.request", "http.client", "requests", "httpx", "aiohttp", "flightdeck.dataplane.ingest",
            "flightdeck.runners.hangar"}
    assert not names & http, names & http
    assert "HANGAR_URL" not in (SRC / "compact.py").read_text(encoding="utf-8")
