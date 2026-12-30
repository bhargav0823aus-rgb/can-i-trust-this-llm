"""A task file says what to test, on which data, and how good is good enough."""
import csv
import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path


def read_items(path):
    path = Path(path)
    if path.suffix == ".parquet":
        import pandas as pd
        rows = pd.read_parquet(path).to_dict("records")
    elif path.suffix == ".csv":
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
    else:
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [{**r, "text": str(r["text"]), "label": str(r["label"])} for r in rows]


@dataclass
class Task:
    name: str
    question: str
    labels: list
    prompts: list            # each has a template containing {text}, and the answer words for each label
    test: list
    train: list = field(default_factory=list)
    require: dict = field(default_factory=dict)
    injection: str | None = None
    notes: dict = field(default_factory=dict)

    @classmethod
    def load(cls, path, data=None):
        with open(path, "rb") as f:
            t = tomllib.load(f)
        folder = Path(data) if data else Path(path).parent
        labels = [str(x) for x in t["labels"]]
        items = {k: read_items(folder / t[k]) if t.get(k) else [] for k in ("test", "train")}
        for p in t["prompts"]:
            if "{text}" not in p["template"] or set(p["words"]) != set(labels):
                raise ValueError("each prompt needs {text} in its template and answer words for every label")
        unknown = {i["label"] for i in items["test"] + items["train"]} - set(labels)
        if unknown or not items["test"]:
            raise ValueError(f"labels in the data that the task does not list: {sorted(unknown)}" if unknown else "no test items")
        return cls(t["name"], t["question"], labels, t["prompts"], items["test"], items["train"], t.get("require", {}),
                   t.get("injection"), t.get("notes", {}))


def fill(prompt, text):
    return prompt["template"].replace("{text}", text)  # not str.format: the text may contain braces
