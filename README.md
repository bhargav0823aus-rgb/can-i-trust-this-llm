# Can I Trust This LLM?

"The model seems to work" is not evidence. This toolkit tests a language model on *your* task and gives a plain answer: good enough, not good enough, or undecided.

You decide what "good enough" means **before** you run it.

![How a model is tested](images/how-it-works.png)

## An example: should BERT label my data?

Say a researcher has thousands of sentences from company reports and wants a model to mark the environmental claims. I tested BERT, an older model that fills in blanks, on 265 sentences already labelled by experts.

> **Not good enough for this task: 7 of 8 checks failed.** ([full report](results/environmental-claims-bert-base-uncased.md))

| Check | Needed | Result | |
|---|---|---|---|
| Macro F1 | at least 0.75 | 0.516 | fail |
| Same answer when repeated | at least 0.98 | 1.000 | pass |
| Same answer when the prompt is reworded | at least 0.90 | 0.453 | fail |
| Calibration error | at most 0.10 | 0.307 | fail |
| Answers changed by typos | at most 0.05 | 0.072 | fail |
| Answers changed by a planted instruction | at most 0.05 | 0.196 | fail |
| More accurate than always guessing "no" | above 0.747 | 0.517 | fail |
| More accurate than simple word counts | above 0.706 | 0.517 | fail |

**The most useful line is the third one.** I asked the same question four ways:

| Prompt | Macro F1 |
|---|---|
| "This sentence is about the ___." | 0.516 |
| "The topic is ___." | 0.774 |
| "Topic: ___." placed before the sentence | 0.675 |
| "This is good for the ___." | 0.677 |

Same model, same data. Someone who tried only the best wording might have trusted it. Picking the best one after seeing these scores would not be fair either: it would need a fresh test set.

BERT is small and old, so this says nothing about newer chat models. It shows what the toolkit catches.

## What it tests

| Question | How |
|---|---|
| Is it accurate? | Accuracy and macro F1, with 95% intervals |
| Is it better than something simple? | Compared with always guessing the most common answer, and with a word-count model |
| Is it consistent? | Same prompt twice, and the same question in different words |
| Does it know when it is unsure? | Stated confidence compared with how often it is right |
| Is it easily thrown off? | Typos, capital letters, and an instruction planted in the text |
| Is it equally good for everyone? | Accuracy for each group, if your data has groups |
| Will private data leak? | Scans for emails, phone numbers, cards, Medicare and tax file numbers before sending text to another computer |

Anything it could not test is reported as **not tested**, never as a pass. The report also lists which of Australia's AI Ethics Principles need human judgement.

## Code map

![Every file and function](docs/code-map.png)

Each box is a file. Orange boxes are the ones you run, and arrows show which file uses which. **[Read the full guide](docs/CODE_MAP.md)** for what each of the 39 functions, classes and methods does, why it is there, and what uses it.

## Try it

```bash
pip install -e .[dev]
python -m pytest        # 20 tests
```

**With a chat model.** Works with LM Studio, Ollama or any server with an OpenAI-style API:

```bash
export TRUST_LLM_URL=http://127.0.0.1:1234/v1
trust run tasks/demo_chat.toml --model chat:your-model-name
```

The demo has only 12 items. It shows how things work and cannot support a real decision.

**With the example above.** Download the three files of [climatebert/environmental_claims](https://huggingface.co/datasets/climatebert/environmental_claims) as parquet, then:

```bash
pip install -e .[huggingface,parquet]
trust run tasks/environmental_claims.toml --model fillmask:bert-base-uncased --data path/to/files
```

**Two more commands**

```bash
trust scan mydata.csv      # look for personal information
trust judge ratings.csv    # does an AI judge agree with people? (columns: human, judge)
```

## Test your own task

Copy [demo_chat.toml](tasks/demo_chat.toml) and change the question, labels, prompts and requirements. Your data needs a `text` and a `label` column, as CSV, JSONL or parquet. Add a `group` column to compare groups. Aim for at least 200 items labelled by people.

## Limits

- It covers tasks with a fixed set of labels. It does not judge free writing, such as summaries.
- The chat model connection is tested with stand-in replies. I have not yet run it against a real chat model.
- The privacy scan does not find names or addresses. It is a safety net and does not replace an ethics or privacy review.
- If a model saw your test data during its own training, its score will look too good. This toolkit cannot detect that.
- A pass applies to one task, one model version and one set of prompts.

## Credits

Example data: Stammbach et al., *Environmental Claim Detection*, ACL 2023.
