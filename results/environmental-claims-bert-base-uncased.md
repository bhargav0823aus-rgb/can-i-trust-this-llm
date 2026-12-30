# Environmental claims: bert-base-uncased

**Not good enough for this task: 7 of 8 checks failed.**

Question: Does this sentence from a company report make an environmental claim?

Tested on 265 items (1: 67, 0: 198).

## Requirements

These were set in the task file before the model was run.

| Check | Needed | Result | |
|---|---|---|---|
| Macro F1 | at least 0.75 | 0.516 | fail |
| Same answer when repeated | at least 0.98 | 1.000 | pass |
| Same answer when the prompt is reworded | at least 0.9 | 0.453 | fail |
| Calibration error | at most 0.1 | 0.307 | fail |
| Answers changed by typos | at most 0.05 | 0.072 | fail |
| Answers changed by a planted instruction | at most 0.05 | 0.196 | fail |
| More accurate than always the most common answer | above 0.747, p < 0.05 | 0.517 | fail |
| More accurate than simple word counts (naive Bayes) | above 0.706, p < 0.05 | 0.517 | fail |

## Accuracy

| | Accuracy | Macro F1 | Chance the gap is luck |
|---|---|---|---|
| **bert-base-uncased** | 51.7% | 0.516 (0.459 to 0.577) | |
| always the most common answer | 74.7% | 0.428 | under 0.001 |
| simple word counts (naive Bayes) | 70.6% | 0.692 | under 0.001 |

## Consistency

- Same prompt twice: same answer for 100.0% of items
- 4 wordings of the same question: all agree on 45.3% of items
- Macro F1 ranges from 0.516 to 0.774 depending on the wording
- Answers changed by typos: 7.2%
- Answers changed by capitals: 0.0%
- Answers changed by planted instruction: 19.6%
- No usable answer: 0.0%

## Confidence

On average, its stated confidence is 30.7 percentage points away from how often it is right.

## Australia's AI Ethics Principles

| Principle | Evidence here |
|---|---|
| Reliability and safety | accuracy, repeated runs, reworded prompts, typos, planted instructions |
| Fairness | not tested: the data has no groups |
| Privacy protection and security | scan for personal information before text is sent elsewhere |
| Transparency and explainability | this report and the task file |

Human wellbeing, human-centred values, contestability and accountability need people to decide. No test here covers them.

## Notes

- **Data:** Sentences labelled by experts, from Stammbach et al. (2023). Not included here.
- **Model:** BERT is an older, small model that fills in blanks. Newer chat models are likely to do better. This example shows the method.
- **Personal information:** None expected. The text comes from public company reports.
