"""`flightdeck metrics labels` on a synthetic gold set (tests/fixtures/labels/gold_calls.jsonl), hand-labelled one call
at a time. The set includes calls the rules get wrong, so CI shows the labeller's real limits: a rule change that lowers
accuracy below BASELINE fails here; one that raises it should raise BASELINE in the same PR. The executor is scored on a
tiny set from a steps file (gold_executor.jsonl, steps.jsonl), since step_labels has no executor.
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pytest
import typer
from conftest import ANSI
from test_process_metrics import build, plane
from typer.testing import CliRunner

from flightdeck.cli import app
from flightdeck.dataplane.duck import connect
from flightdeck.metrics.labels import score

GOLD = Path(__file__).parent / "fixtures" / "labels" / "gold_calls.jsonl"
BASELINE = 0.91  # first-label accuracy of the rules on this set; only goes up


def _setup(tmp_path: Path) -> tuple[Path, Path]:
    calls = [json.loads(line) for line in GOLD.read_text().splitlines()]
    data = plane(tmp_path / "plane", build([(c["tool"], c["input"], "", True) for c in calls], run="run-gold"))
    gold = tmp_path / "gold.jsonl"  # build() gives call n the hangar.seq 2n + 1
    gold.write_text("".join(json.dumps({"run_id": "run-gold", "seq": 2 * n + 1, "label": c["label"],
                                        "labels": c["labels"]}) + "\n" for n, c in enumerate(calls)))
    return data, gold


def test_every_gold_call_is_labelled_and_first_is_in_taxonomy_order() -> None:
    order = ["reference", "vcs", "test", "edit", "setup", "plan", "pr", "ci_wait", "review", "tracker", "explore",
             "verify", "other"]
    for c in map(json.loads, GOLD.read_text().splitlines()):
        assert c["label"] == c["labels"][0] and c["labels"] == sorted(c["labels"], key=order.index), c


def test_rules_meet_the_baseline(tmp_path: Path) -> None:
    data, gold = _setup(tmp_path)
    got = score(connect(str(data)), str(gold))
    assert got["unmatched"] == 0 and got["accuracy"] >= BASELINE, got["misses"]
    assert got["labels"]["test"]["recall"] >= 0.8 and got["labels"]["edit"]["precision"] == 1.0


def test_cli_prints_scores_and_fails_under_min_accuracy(tmp_path: Path) -> None:
    data, gold = _setup(tmp_path)
    args = ["metrics", "labels", "--gold", str(gold), "--data", str(data)]
    ok = CliRunner().invoke(app, args)
    assert ok.exit_code == 0, ok.output
    assert ok.output.startswith("46 gold calls, 0 not in the data plane; accuracy ")
    assert "label\tprecision\trecall\tsupport" in ok.output and "miss\trun-gold\t" in ok.output
    low = CliRunner().invoke(app, [*args, "--min-accuracy", "1"])
    assert low.exit_code == 1


def test_gold_calls_missing_from_the_plane_are_counted(tmp_path: Path) -> None:
    data, _ = _setup(tmp_path)
    gold = tmp_path / "other.jsonl"
    gold.write_text(json.dumps({"run_id": "run-x", "seq": 1, "label": "edit"}) + "\n")
    assert score(connect(str(data)), str(gold))["unmatched"] == 1


EXECUTOR_GOLD = GOLD.with_name("gold_executor.jsonl")  # run-syn, with an executor per call
STEPS = GOLD.with_name("steps.jsonl")  # trace-compiler's interchange: an executor and an activity wrong, one missing,
# and seq 13 with a null activity (undetermined), which is still in the file and has its executor scored


def test_executor_is_scored_from_a_steps_file() -> None:
    got = score(duckdb.connect(), str(EXECUTOR_GOLD), str(STEPS))
    assert (got["calls"], got["unmatched"], got["accuracy"]) == (12, 1, 9 / 11)
    assert [(m["seq"], m["want"], m["got"]) for m in got["misses"]] == [(9, "other", "verify"), (13, "other",
                                                                         "undetermined")]
    ex = got["executor"]
    assert (ex["calls"], ex["unmatched"], ex["accuracy"]) == (11, 1, 0.9)  # seq 10 has no predicted executor
    assert ex["labels"]["script"] == {"precision": 0.8, "recall": 1.0, "support": 4}
    assert ex["labels"]["template"]["recall"] == 2 / 3 and ex["labels"]["agent"]["precision"] == 1.0
    assert [(m["seq"], m["want"], m["got"]) for m in ex["misses"]] == [(6, "template", "script")]


def test_cli_scores_steps_without_a_data_plane() -> None:
    out = CliRunner().invoke(app, ["metrics", "labels", "--gold", str(EXECUTOR_GOLD), "--steps", str(STEPS)],
                             env={"FLIGHTDECK_DATA_URI": ""})
    assert out.exit_code == 0, out.output
    assert out.output.startswith("12 gold calls, 1 not in the steps file; accuracy 82%\n")
    assert "executor: 11 gold calls, 1 without a predicted executor; accuracy 90%\n" in out.output
    assert "script\t80%\t100%\t4\n" in out.output
    assert "miss executor\trun-syn\t6\twant template\tgot script\t" in out.output
    none = CliRunner().invoke(app, ["metrics", "labels", "--gold", str(EXECUTOR_GOLD)], env={"FLIGHTDECK_DATA_URI": ""})
    assert none.exit_code != 0 and "--steps" in ANSI.sub("", none.output)


def test_executor_from_the_data_plane_is_unscored_and_leaves_the_label_output_alone(tmp_path: Path) -> None:
    data, gold = _setup(tmp_path)
    old = CliRunner().invoke(app, ["metrics", "labels", "--gold", str(gold), "--data", str(data)]).output
    assert "executor" not in old  # a gold set without executors prints what it always did
    with_ex = tmp_path / "with_executor.jsonl"
    with_ex.write_text("".join(json.dumps({**json.loads(line), "executor": "agent"}) + "\n"
                               for line in gold.read_text().splitlines()))
    new = CliRunner().invoke(app, ["metrics", "labels", "--gold", str(with_ex), "--data", str(data)]).output
    assert new.startswith(old)  # step_labels has no executor column: it counts every call as unpredicted
    assert new[len(old):].startswith("executor: 46 gold calls, 46 without a predicted executor (step_labels has none")
    assert score(connect(str(data)), str(with_ex))["executor"]["accuracy"] is None


def test_a_gold_executor_outside_the_three_is_refused(tmp_path: Path) -> None:
    for bad in ["Script", "human", 1, ""]:
        gold = tmp_path / "bad.jsonl"
        gold.write_text(json.dumps({"run_id": "run-syn", "seq": 1, "label": "explore", "executor": bad}) + "\n")
        with pytest.raises(typer.BadParameter, match="script, template or agent"):
            score(duckdb.connect(), str(gold), str(STEPS))
        out = CliRunner().invoke(app, ["metrics", "labels", "--gold", str(gold), "--steps", str(STEPS)])
        assert out.exit_code == 2 and repr(str(bad)) in ANSI.sub("", out.output), out.output
