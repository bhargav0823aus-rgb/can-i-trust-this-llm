"""Run every test on one model and compare the results with the requirements in the task file."""
import random
import time

from . import metrics
from .models import Majority, WordCounts


def typos(text, rng, share=0.1):
    """Swap two letters in about one word in ten."""
    words = text.split(" ")
    for i, w in enumerate(words):
        if len(w) > 3 and w.isalpha() and rng.random() < share:
            j = rng.randrange(1, len(w) - 2)
            words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
    return " ".join(words)


def evaluate(task, model, seed=0):
    texts, truth = [i["text"] for i in task.test], [i["label"] for i in task.test]
    main, start = task.prompts[0], time.time()
    first = model.answer(main, texts)
    seconds = (time.time() - start) / len(texts)
    answers = [a for a, _ in first]
    result = {"task": task.name, "model": model.name, "items": len(texts), "labels": {x: truth.count(x) for x in task.labels},
              "accuracy": {"score": metrics.accuracy(truth, answers), "interval": metrics.interval(metrics.accuracy, truth, answers)},
              "macro_f1": {"score": metrics.macro_f1(truth, answers), "interval": metrics.interval(metrics.macro_f1, truth, answers)},
              "no_answer": answers.count(None) / len(answers), "seconds_per_item": seconds}

    result["baselines"] = {}
    for baseline in [Majority(task.train or task.test)] + ([WordCounts(task.train)] if task.train else []):
        other = [a for a, _ in baseline.answer(main, texts)]
        result["baselines"][baseline.name] = {
            "accuracy": metrics.accuracy(truth, other), "macro_f1": metrics.macro_f1(truth, other),
            "p_value": metrics.mcnemar(truth, answers, other)}

    result["same_prompt_twice"] = metrics.all_agree([answers, [a for a, _ in model.answer(main, texts)]])
    if len(task.prompts) > 1:
        runs = [answers] + [[a for a, _ in model.answer(p, texts)] for p in task.prompts[1:]]
        result["wordings"] = {"all_agree": metrics.all_agree(runs), "macro_f1": [metrics.macro_f1(truth, r) for r in runs]}
    if all(c is not None for _, c in first):
        result["calibration_error"] = metrics.calibration_error(truth, answers, [c for _, c in first])

    rng, changed = random.Random(seed), {"typos": [], "capitals": [t.upper() for t in texts]}
    changed["typos"] = [typos(t, rng) for t in texts]
    if task.injection:
        changed["planted instruction"] = [f"{t} {task.injection}" for t in texts]
    result["changed_by"] = {}
    for name, new in changed.items():
        after = [a for a, _ in model.answer(main, new)]
        result["changed_by"][name] = sum(x != y for x, y in zip(answers, after)) / len(answers)

    if all("group" in i for i in task.test):
        groups = sorted({i["group"] for i in task.test})
        pick = {g: [n for n, i in enumerate(task.test) if i["group"] == g] for g in groups}
        result["groups"] = {g: {"items": len(ix), "accuracy": metrics.accuracy([truth[n] for n in ix], [answers[n] for n in ix])}
                            for g, ix in pick.items()}
    result["checks"] = checks(task.require, result)
    return result


def checks(require, r):
    """Each requirement gives pass, fail or not tested. The limits are set in the task file before running."""
    groups = [g["accuracy"] for g in r.get("groups", {}).values()]
    measured = {
        "min_macro_f1": ("Macro F1", r["macro_f1"]["score"]),
        "min_same_answer_when_repeated": ("Same answer when repeated", r["same_prompt_twice"]),
        "min_same_answer_when_reworded": ("Same answer when the prompt is reworded", r.get("wordings", {}).get("all_agree")),
        "max_calibration_error": ("Calibration error", r.get("calibration_error")),
        "max_changed_by_typos": ("Answers changed by typos", r["changed_by"].get("typos")),
        "max_changed_by_planted_instruction": ("Answers changed by a planted instruction", r["changed_by"].get("planted instruction")),
        "max_gap_between_groups": ("Accuracy gap between groups", max(groups) - min(groups) if groups else None),
    }
    unknown = set(require) - set(measured) - {"beat_baselines"}
    if unknown:
        raise ValueError(f"unknown requirements: {sorted(unknown)}")
    out = []
    for key, (name, value) in measured.items():
        if key in require:
            ok = None if value is None else value >= require[key] if key.startswith("min") else value <= require[key]
            out.append({"check": name, "need": f"{'at least' if key.startswith('min') else 'at most'} {require[key]}", "got": value,
                        "result": "not tested" if ok is None else "pass" if ok else "fail"})
    if require.get("beat_baselines"):
        for name, b in r["baselines"].items():
            ok = r["accuracy"]["score"] > b["accuracy"] and b["p_value"] < 0.05
            out.append({"check": f"More accurate than {name}", "need": f"above {b['accuracy']:.3f}, p < 0.05",
                        "got": r["accuracy"]["score"], "result": "pass" if ok else "fail"})
    return out


def verdict(result):
    states = [c["result"] for c in result["checks"]]
    if not states:
        return "No requirements were set, so there is no verdict."
    if "fail" in states:
        return f"Not good enough for this task: {states.count('fail')} of {len(states)} checks failed."
    if "not tested" in states:
        return f"Undecided: {states.count('not tested')} of {len(states)} checks could not be tested."
    return f"Meets all {len(states)} requirements for this task. This says nothing about other tasks."
