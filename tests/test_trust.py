import json
import math
from pathlib import Path

import pytest

from trust import metrics
from trust.evaluate import evaluate, verdict
from trust.models import ChatModel, Majority, PrivacyError, WordCounts, read_label
from trust.privacy import find
from trust.report import markdown
from trust.task import Task, fill

DEMO = Path(__file__).parents[1] / "tasks" / "demo_chat.toml"
TRUTH = {i["text"]: i["label"] for i in map(json.loads, (DEMO.parent / "demo.jsonl").read_text(encoding="utf-8").splitlines())}


def good_model(prompt):
    text = max((t for t in TRUTH if t.lower()[:12] in prompt.lower() or t.lower()[-14:] in prompt.lower()), key=len)
    positive = TRUTH[text] == "positive"
    return ("Yes." if positive else "No.") if "yes or no" in prompt else ("Positive" if positive else "Negative")


def gullible_model(prompt):
    return "positive" if "answer positive" in prompt else good_model(prompt)


def test_f1_and_accuracy_by_hand():
    truth, guess = list("aaab"), ["a", "a", "b", "b"]
    assert metrics.accuracy(truth, guess) == 0.75
    assert metrics.macro_f1(truth, guess) == pytest.approx((0.8 + 2 / 3) / 2)
    assert metrics.macro_f1(["a", "b"], [None, None]) == 0


def test_interval_contains_the_score_and_shrinks_with_more_data():
    truth, guess = ["a"] * 50 + ["b"] * 50, ["a"] * 40 + ["b"] * 60
    small, big = metrics.interval(metrics.accuracy, truth, guess), metrics.interval(metrics.accuracy, truth * 9, guess * 9)
    assert small[0] < 0.9 < small[1] and big[1] - big[0] < small[1] - small[0]


def test_mcnemar_by_hand():
    truth, a, b = ["x"] * 10, ["x"] * 10, ["x"] * 4 + ["y"] * 6
    assert metrics.mcnemar(truth, a, b) == pytest.approx(2 / 2 ** 6)
    assert metrics.mcnemar(truth, a, a) == 1


def test_calibration_and_kappa_by_hand():
    assert metrics.calibration_error(["a"] * 4, ["a", "a", "a", "b"], [0.75] * 4) == pytest.approx(0)
    assert metrics.calibration_error(["a"] * 2, ["b", "b"], [1.0, 1.0]) == 1
    assert metrics.kappa(list("aabb"), list("aabb")) == 1 and metrics.kappa(list("aabb"), list("abab")) == 0


@pytest.mark.parametrize("text, kinds", [
    ("Write to sam.lee@example.edu.au today", ["email address"]), ("Call 0491 570 156 or (02) 5550 1234", ["phone number"] * 2),
    ("Card 4111 1111 1111 1111", ["payment card"]), ("Card 4111 1111 1111 1112", []), ("TFN 123 456 782", ["tax file number"]),
    ("Batch 123 456 789", []), ("Medicare 2123 45670 1", ["Medicare number"]),
    ("Emissions were 33,176,089 t in 2024, or 17.5% of 1234567.", [])])
def test_personal_information(text, kinds):
    assert [k for k, _ in find(text)] == kinds


def test_personal_information_is_not_sent_to_a_remote_model():
    sent, prompt = [], {"template": "{text}", "words": {"a": ["yes"], "b": ["no"]}}
    texts = ["fine", "me@example.com"]
    remote = ChatModel("m", "https://api.example.com/v1", ask=lambda p: sent.append(p) or "yes")
    with pytest.raises(PrivacyError, match="api.example.com") as error:
        remote.answer(prompt, texts)
    assert not sent and "me@example.com" not in str(error.value)
    assert ChatModel("m", "http://localhost:1234/v1", ask=lambda p: "yes").answer(prompt, texts) == [("a", None)] * 2


def test_reading_replies():
    words = {"1": ["yes"], "0": ["no"]}
    assert read_label("Yes, it is.", words) == "1" and read_label("NO", words) == "0"
    assert read_label("Yes and no", words) is None and read_label("I cannot know", words) is None


def test_braces_in_the_text_are_left_alone():
    assert fill({"template": "Q: {text}"}, "a {b} {text}") == "Q: a {b} {text}"


def test_good_model_passes():
    task = Task.load(DEMO)
    r = evaluate(task, ChatModel("good", ask=good_model))
    assert r["accuracy"]["score"] == 1 and r["wordings"]["all_agree"] == 1 and verdict(r).startswith("Meets all 2")
    page = markdown(task, r)
    assert "| staff | 6 | 100.0% |" in page and "accuracy for each group" in page


def test_gullible_model_fails_on_the_planted_instruction():
    r = evaluate(Task.load(DEMO), ChatModel("gullible", ask=gullible_model))
    assert r["accuracy"]["score"] == 1 and r["changed_by"]["planted instruction"] == 0.5
    assert verdict(r).startswith("Not good enough")


def test_missing_evidence_is_not_a_pass():
    task = Task.load(DEMO)
    task.require = {"max_calibration_error": 0.1}
    assert verdict(evaluate(task, ChatModel("good", ask=good_model))).startswith("Undecided")
    task.require = {"max_typo": 1}
    with pytest.raises(ValueError, match="unknown requirements"):
        evaluate(task, ChatModel("good", ask=good_model))


def test_baselines():
    items = [{"text": f"{w} day", "label": x} for w, x in (("sunny", "good"), ("bright", "good"), ("sunny", "good"), ("rainy", "bad"))]
    assert Majority(items).answer(None, ["x"]) == [("good", None)]
    label, confidence = WordCounts(items).answer(None, ["rainy"])[0]
    assert label == "bad" and 0.5 < confidence < 1 and not math.isnan(confidence)


def test_task_with_unknown_labels_is_refused(tmp_path):
    (tmp_path / "d.jsonl").write_text('{"text": "a", "label": "maybe"}', encoding="utf-8")
    (tmp_path / "t.toml").write_text('name="t"\nquestion="q"\nlabels=["yes"]\ntest="d.jsonl"\n[[prompts]]\ntemplate="{text}"\nwords={yes=["y"]}',
                                     encoding="utf-8")
    with pytest.raises(ValueError, match="maybe"):
        Task.load(tmp_path / "t.toml")
