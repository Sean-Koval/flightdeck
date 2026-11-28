#!/usr/bin/env python3
"""Time one `ingest job`, `ingest session` and `ingest experiment` write (`write_unit`) into a large synthetic data
plane (KAN-633, KAN-634).

The plane holds UNITS units, half jobs and half sessions, spread over DAYS days, plus one experiment part a day. Each
unit has RUNS runs copied from the synthetic fixture traces in `tests/fixtures/hangar/` (ADR-0002), with SPANS times
their spans and events. Parts are written with flightdeck's own writer (`schema.write_partitioned`), and no run sits in
two parts, as `write_unit` leaves a plane. One session part holds the runs of the job the bench then ingests, so that
job's write takes them out of it; the bench's session overlaps no job. The bench's experiment has one trial run as
the job of unit 1, so its write takes that job's part out. Each case starts from a fresh copy of the plane and only
the `write_unit` call is timed; the median of REPEAT runs is printed.

    python scripts/bench_ingest.py [--units 500] [--days 30] [--runs 3] [--spans 20] [--repeat 5]
"""

from __future__ import annotations

import argparse
import copy
import shutil
import statistics
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

from flightdeck.dataplane import schema
from flightdeck.dataplane.ingest import Tables, read_trace_file, write_unit

FIX = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "hangar"


def unit_rows(base: Tables, tag: str, day: str, runs: int, spans: int, job: str | None = None) -> Tables:
    """`runs` copies of a fixture unit's rows on `day`, run ids `<tag>-<n>`, each span and event `spans` times. Rows
    of a hangar job are of job `job`, by default `tag`."""
    out: Tables = {name: [] for name in base}
    for n in range(runs):
        for name, rows in base.items():
            times = spans if name in ("spans", "events") else 1
            out[name] += [{**copy.deepcopy(r), "run_id": f"{tag}-{n}", "dt": day}
                          | ({"span_id": f"{r['span_id']}{k:04d}"} if "span_id" in r else {})
                          | ({"job_id": job or tag} if r.get("job_id") else {})
                          for r in rows for k in range(times)]
    return out


def build(root: Path, units: int, days: int, runs: int, spans: int, job: Tables, session: Tables) -> None:
    """The plane: `units` job and session parts over `days` days, plus one experiment part a day."""
    first = date(2026, 10, 1)
    for i in range(units):
        day = str(first + timedelta(days=i % days))
        kind, base = ("job", job) if i % 2 else ("session", session)
        tag = "job-main" if i == 0 else f"{kind}-{i}"  # unit 0: the main session of the job the bench ingests
        for name, rows in unit_rows(base, f"run-{tag}", day, runs, spans).items():
            schema.write_partitioned(name, rows, str(root), f"part-{kind}-{'ses' if kind == 'session' else 'job'}-{i}")
    for d in range(days):
        day = str(first + timedelta(days=d))
        for name, rows in unit_rows(job, f"run-exp-{d}", day, runs, spans).items():
            schema.write_partitioned(name, rows, str(root), f"part-experiment-exp-{d}")


def timed(plane: Path, tables: Tables, units: tuple[str, ...], repeat: int) -> list[float]:
    """Seconds of `write_unit` per run, each into a fresh copy of the plane."""
    took = []
    for _ in range(repeat):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "plane"
            shutil.copytree(plane, out)
            start = time.perf_counter()
            write_unit(copy.deepcopy(tables), str(out), *units)
            took.append(time.perf_counter() - start)
    return took


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Time write_unit on a large synthetic data plane.")
    for flag, default in (("--units", 500), ("--days", 30), ("--runs", 3), ("--spans", 20), ("--repeat", 5)):
        parser.add_argument(flag, type=int, default=default)
    a = parser.parse_args(argv)
    manifest = [FIX / "manifest_turn.json"]
    job = read_trace_file(FIX / "trace_job.json", manifest)[1]
    session = read_trace_file(FIX / "trace_session_good.json", manifest)[1]
    day = str(date(2026, 10, 1) + timedelta(days=a.days - 1))
    cases = {"ingest job": (unit_rows(job, "run-job-main", day, a.runs, a.spans), ("job-bench",)),
             "ingest session": (unit_rows(session, "run-new-session", day, a.runs, a.spans),
                                ("session-ses-bench", "session-bench")),
             "ingest experiment": (unit_rows(job, "run-exp-new", day, a.runs, a.spans, "run-job-1"),
                                   ("experiment-bench",))}
    with tempfile.TemporaryDirectory() as tmp:
        plane = Path(tmp) / "plane"
        build(plane, a.units, a.days, a.runs, a.spans, job, session)
        files = list(plane.rglob("*.parquet"))
        print(f"plane: {a.units} units over {a.days} days, {a.runs} runs a unit, {len(files)} Parquet files, "
              f"{sum(f.stat().st_size for f in files) / 1e6:.1f} MB")
        for what, (tables, units) in cases.items():
            took = timed(plane, tables, units, a.repeat)
            print(f"{what:<18} median {statistics.median(took):.3f}s  (" + ", ".join(f"{t:.3f}" for t in took) + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
