import argparse
import csv
import json
import re
import sys
from pathlib import Path

from . import metrics
from .evaluate import evaluate, verdict
from .models import ChatModel, FillMaskModel, WordCounts
from .privacy import find
from .report import markdown
from .task import Task, read_items


def main():
    p = argparse.ArgumentParser(prog="trust", description="Is this model good enough for my task?")
    sub = p.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="test a model on a task")
    run.add_argument("task")
    run.add_argument("--model", required=True, help="chat:NAME, fillmask:NAME, or words for the simple baseline")
    run.add_argument("--data", help="folder with the task's data files")
    run.add_argument("--allow-personal-data", action="store_true", help="send texts to a remote model even if the scan finds something")
    run.add_argument("--out", default="results")
    scan = sub.add_parser("scan", help="look for personal information in a data file")
    scan.add_argument("file")
    judge = sub.add_parser("judge", help="compare an AI judge with human labels in a CSV file")
    judge.add_argument("file", help="CSV with the columns human and judge")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if a.command == "scan":
        hits = [(n, kind) for n, item in enumerate(read_items(a.file)) for kind, _ in find(item["text"])]
        for n, kind in hits:
            print(f"item {n}: {kind}")  # the information itself is never printed
        print(f"{len(hits)} possible pieces of personal information found. Names and addresses are not checked.")
        return
    if a.command == "judge":
        with open(a.file, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        human, ai = [r["human"] for r in rows], [r["judge"] for r in rows]
        lo, hi = metrics.interval(metrics.kappa, human, ai)
        print(f"{len(rows)} items, {metrics.accuracy(human, ai):.1%} agree, kappa {metrics.kappa(human, ai):.2f} ({lo:.2f} to {hi:.2f})")
        return

    task = Task.load(a.task, a.data)
    kind, _, name = a.model.partition(":")
    if kind == "chat":
        model = ChatModel(name, allow_personal_data=a.allow_personal_data)
    elif kind == "fillmask":
        model = FillMaskModel(name)
    elif kind == "words" and task.train:
        model = WordCounts(task.train)
    else:
        p.error("--model must be chat:NAME, fillmask:NAME, or words (which needs training data)")
    result = evaluate(task, model)
    out = Path(a.out)
    out.mkdir(exist_ok=True)
    stem = re.sub(r"[^a-z0-9]+", "-", f"{Path(a.task).stem}-{name or kind}".lower())
    (out / f"{stem}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (out / f"{stem}.md").write_text(markdown(task, result), encoding="utf-8")
    print(verdict(result))
    print(f"Saved {out / stem}.md")


if __name__ == "__main__":
    main()
