"""Write the results as a short page that a non-specialist can read."""
from .evaluate import verdict

# Australia's AI Ethics Principles that these tests give some evidence about. The other principles
# need human judgement, and the report says so.
PRINCIPLES = [("Reliability and safety", "accuracy, repeated runs, reworded prompts, typos, planted instructions"),
              ("Fairness", "accuracy for each group, if the data has a group column"),
              ("Privacy protection and security", "scan for personal information before text is sent elsewhere"),
              ("Transparency and explainability", "this report and the task file")]


def percent(x):
    return "not measured" if x is None else f"{x:.1%}"


def markdown(task, r):
    lo, hi = r["macro_f1"]["interval"]
    out = [f"# {r['task']}: {r['model']}", "", f"**{verdict(r)}**", "", f"Question: {task.question}", "",
           f"Tested on {r['items']} items ({', '.join(f'{k}: {v}' for k, v in r['labels'].items())}).", "",
           "## Requirements", "", "These were set in the task file before the model was run.", "",
           "| Check | Needed | Result | |", "|---|---|---|---|"]
    out += [f"| {c['check']} | {c['need']} | {'n/a' if c['got'] is None else format(c['got'], '.3f')} | {c['result']} |" for c in r["checks"]]
    out += ["", "## Accuracy", "", "| | Accuracy | Macro F1 | Chance the gap is luck |", "|---|---|---|---|",
            f"| **{r['model']}** | {percent(r['accuracy']['score'])} | {r['macro_f1']['score']:.3f} ({lo:.3f} to {hi:.3f}) | |"]
    out += [f"| {n} | {percent(b['accuracy'])} | {b['macro_f1']:.3f} | {'under 0.001' if b['p_value'] < 0.001 else format(b['p_value'], '.3f')} |"
            for n, b in r["baselines"].items()]
    out += ["", "## Consistency", "", f"- Same prompt twice: same answer for {percent(r['same_prompt_twice'])} of items"]
    if "wordings" in r:
        scores = r["wordings"]["macro_f1"]
        out += [f"- {len(scores)} wordings of the same question: all agree on {percent(r['wordings']['all_agree'])} of items",
                f"- Macro F1 ranges from {min(scores):.3f} to {max(scores):.3f} depending on the wording"]
    out += [f"- Answers changed by {k}: {percent(v)}" for k, v in r["changed_by"].items()]
    out += [f"- No usable answer: {percent(r['no_answer'])}"]
    if "calibration_error" in r:
        out += ["", "## Confidence", "", f"On average, its stated confidence is {r['calibration_error'] * 100:.1f} percentage points away from "
                                         "how often it is right."]
    if "groups" in r:
        out += ["", "## Groups", "", "| Group | Items | Accuracy |", "|---|---|---|"]
        out += [f"| {g} | {v['items']} | {percent(v['accuracy'])} |" for g, v in r["groups"].items()]
    out += ["", "## Australia's AI Ethics Principles", "", "| Principle | Evidence here |", "|---|---|"]
    out += [f"| {p} | {e if p != 'Fairness' or 'groups' in r else 'not tested: the data has no groups'} |" for p, e in PRINCIPLES]
    out += ["", "Human wellbeing, human-centred values, contestability and accountability need people to decide. No test here covers them."]
    if task.notes:
        out += ["", "## Notes", ""] + [f"- **{k.replace('_', ' ').capitalize()}:** {v}" for k, v in task.notes.items()]
    return "\n".join(out) + "\n"
