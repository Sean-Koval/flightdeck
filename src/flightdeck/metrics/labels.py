"""`flightdeck metrics labels`: how often `step_labels` agrees with a hand-labelled gold set (docs/label-gold-sets.md).
A gold file has a JSON line per tool call. Real gold sets are team data and stay in the private data repo."""

from __future__ import annotations

import os

import duckdb
import typer

from flightdeck.dataplane.duck import connect

# Predictions: the data plane's step_labels (no executor), or trace-compiler's steps file (--steps). A null activity
# (an activity rule was undetermined) is still a call in the file, with a wrong label, so its executor is scored
PLANE = "select run_id, seq, label, labels, tool_input, null::varchar as executor from step_labels"
STEPS = """select run_id, seq, coalesce(activity, 'undetermined') as label, [label] as labels, tool as tool_input,
executor from read_json(?, format = 'newline_delimited', columns = {run_id: 'varchar', seq: 'bigint', tool: 'varchar',
               activity: 'varchar', executor: 'varchar'})"""
SQL = """select g.run_id, g.seq, g.label, coalesce(g.labels, [g.label]), s.label, s.labels, s.tool_input, g.executor,
    s.executor from read_json(?, format = 'newline_delimited', columns = {run_id: 'varchar', seq: 'bigint',
    label: 'varchar', labels: 'varchar[]', executor: 'varchar'}) g
left join s using (run_id, seq) order by g.run_id, g.seq"""


def _part(rows: list[tuple]) -> dict:
    """Rows of (run_id, seq, want, want set, got, got set, input): accuracy, each value's precision and recall."""
    found = [r for r in rows if r[4] is not None]
    per: dict[str, list[int]] = {}  # label: [true positives, false positives, false negatives]
    for _, _, _, want, _, got, _ in found:
        for lab in set(want) | set(got):
            n = per.setdefault(lab, [0, 0, 0])
            n[0 if lab in want and lab in got else 1 if lab in got else 2] += 1
    return {"calls": len(rows), "unmatched": len(rows) - len(found),
            "accuracy": sum(r[2] == r[4] for r in found) / len(found) if found else None,
            "labels": {k: {"precision": tp / (tp + fp) if tp + fp else None,
                           "recall": tp / (tp + fn) if tp + fn else None, "support": tp + fn}
                       for k, (tp, fp, fn) in sorted(per.items())},
            "misses": [{"run_id": r[0], "seq": r[1], "want": r[2], "got": r[4], "labels": r[5],
                        "input": (r[6] or "")[:80]} for r in found if r[2] != r[4]]}


def score(con: duckdb.DuckDBPyConnection, gold: str, steps: str | None = None) -> dict:
    """The first label and the label sets, and under `executor` the same for gold calls that carry one."""
    rows = con.execute(f"with s as ({STEPS if steps else PLANE}) {SQL}", [steps, gold] if steps else [gold]).fetchall()
    if bad := {r[7] for r in rows} - {None, "script", "template", "agent"}:
        raise typer.BadParameter(f"gold executor must be script, template or agent, not {', '.join(map(repr, bad))}")
    ex = [(r[0], r[1], r[7], [r[7]], r[8], [r[8]], r[6]) for r in rows if r[7] and r[4] is not None]
    return {**_part([r[:7] for r in rows]), "executor": _part(ex) if any(r[7] for r in rows) else None}


def labels(
    gold: str = typer.Option(..., help="Gold file: JSON lines of run_id, seq, label, optional labels and executor."),
    data: str = typer.Option(None, "--data", envvar="FLIGHTDECK_DATA_URI", help="Data plane root (or --steps)."),
    steps: str = typer.Option(None, help="Score a steps file (JSON lines of run_id, seq, activity, executor) instead "
                              "of the data plane's step_labels."),
    min_accuracy: float = typer.Option(0.0, help="Exit 1 when first-label accuracy is below this."),
) -> None:
    """Score step labels against a hand-labelled gold set: accuracy, per-label precision and recall, the misses."""
    if not (data or steps):
        raise typer.BadParameter("give --data or --steps")
    out = score(duckdb.connect() if steps else connect(os.path.expanduser(data)), os.path.expanduser(gold),
                steps and os.path.expanduser(steps))
    pct = (lambda x: "-" if x is None else f"{x:.0%}")  # noqa: E731
    where = "the steps file" if steps else "the data plane"
    typer.echo(f"{out['calls']} gold calls, {out['unmatched']} not in {where}; accuracy {pct(out['accuracy'])}")
    for name, part in [("label", out), ("executor", out["executor"])]:
        if part is None:  # a gold set without executors prints what it always did
            continue
        if part is not out:
            typer.echo(f"executor: {part['calls']} gold calls, {part['unmatched']} without a predicted executor"
                       f"{'' if steps else ' (step_labels has none: use --steps)'}; accuracy {pct(part['accuracy'])}")
        typer.echo(f"{name}\tprecision\trecall\tsupport")
        for k, v in part["labels"].items():
            typer.echo(f"{k}\t{pct(v['precision'])}\t{pct(v['recall'])}\t{v['support']}")
        for m in part["misses"]:
            typer.echo(f"miss{' executor' * (part is not out)}\t{m['run_id']}\t{m['seq']}\twant {m['want']}\t"
                       f"got {m['got']}\t{m['input']!r}")
    if out["accuracy"] is None or out["accuracy"] < min_accuracy:
        raise typer.Exit(1)
