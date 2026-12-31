# Code map: LLM Evaluation Toolkit

Every file, class, method and function in this project: what it does, and why it is there.

![Code map](code-map.png)


## Files

| File | What it is for | Uses |
|---|---|---|
| [task.py](../src/trust/task.py) | Reads a task file: what to test, on which data, and how good is good enough. | nothing else here |
| [models.py](../src/trust/models.py) | The models that can be tested, and two simple baselines. | [privacy.py](#privacypy), [task.py](#taskpy) |
| [privacy.py](../src/trust/privacy.py) | Looks for personal information. | nothing else here |
| [metrics.py](../src/trust/metrics.py) | Every measurement, written out in full. | nothing else here |
| [evaluate.py](../src/trust/evaluate.py) | Runs every test and compares the results with your requirements. | [metrics.py](#metricspy), [models.py](#modelspy) |
| [report.py](../src/trust/report.py) | Writes a page that anyone can read. | [evaluate.py](#evaluatepy) |
| [cli.py](../src/trust/cli.py) | The commands you type. | [metrics.py](#metricspy), [evaluate.py](#evaluatepy), [models.py](#modelspy), [privacy.py](#privacypy), [report.py](#reportpy), [task.py](#taskpy) |

## task.py

Reads a task file: what to test, on which data, and how good is good enough.

Everything about a test is in one text file: the question, the labels, the prompts and the limits. The file is checked when it is loaded. A label that nobody listed or a prompt without a place for the text stops the program at once, and not after an hour of work.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`read_items()`](../src/trust/task.py#L9) | Reads data from CSV, JSONL or parquet<br>*Takes* `path` | You can use whatever format you have | `Task.load`, `main` in cli.py |
| [`class Task`](../src/trust/task.py#L23) | Everything about one task | The same object is used by every test | `main` in cli.py |
| [`.load()`](../src/trust/task.py#L35) | Reads the file and checks it for mistakes<br>*Takes* `path`, `data=None` | A wrong label is caught before any model runs | `main` in cli.py |
| [`fill()`](../src/trust/task.py#L51) | Puts a text into a prompt<br>*Takes* `prompt`, `text` | Safe even if the text contains curly brackets | `ChatModel.answer` in models.py, `FillMaskModel.answer` in models.py |

## models.py

The models that can be tested, and two simple baselines.

All models answer in the same form: a label and, if they have one, a confidence. So the rest of the program does not need to know what it is testing.

The two simple models at the end are important. `Majority` always gives the most common answer, and `WordCounts` only counts words. If a large model cannot beat them, it is not worth using.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`class PrivacyError`](../src/trust/models.py#L14) | Raised when personal information would leave the computer | Stops the run before anything is sent | `ChatModel.answer` |
| [`class ChatModel`](../src/trust/models.py#L18) | Talks to a chat model through the kind of web address that most tools offer | The same code tests a model on your computer or a hosted one | `main` in cli.py |
| [`.__init__()`](../src/trust/models.py#L21) | Stores the name and address<br>*Takes* `name`, `url=None`, `ask=None`, `allow_personal_data=False` | A local address is the default | runs when you create one |
| [`.is_local()`](../src/trust/models.py#L25) | Says whether the model runs on this computer | Private data may stay, but not leave | `.answer()` |
| [`._ask()`](../src/trust/models.py#L28) | Sends one prompt and returns the reply<br>*Takes* `prompt` | The only place that contacts the server | `.__init__()` |
| [`.answer()`](../src/trust/models.py#L37) | Scans for private data, then asks about each text<br>*Takes* `prompt`, `texts` | If the model is not on your computer and the scan finds something, nothing is sent | `evaluate` in evaluate.py |
| [`read_label()`](../src/trust/models.py#L46) | Finds the answer in a reply<br>*Takes* `reply`, `words` | An unclear reply counts as no answer | `ChatModel.answer` |
| [`class FillMaskModel`](../src/trust/models.py#L52) | A model like BERT that fills in a blank | An example that needs no server | `main` in cli.py |
| [`.__init__()`](../src/trust/models.py#L58) | Loads the model and its tokenizer<br>*Takes* `name`, `batch=32` | Uses the graphics card if there is one, which is much faster | runs when you create one |
| [`.answer()`](../src/trust/models.py#L66) | Compares how likely each answer word is<br>*Takes* `prompt`, `texts` | Also gives a confidence | `evaluate` in evaluate.py |
| [`class Majority`](../src/trust/models.py#L87) | Always gives the most common answer | Any useful model must beat this | `evaluate` in evaluate.py |
| [`.__init__()`](../src/trust/models.py#L92) | Finds the most common answer<br>*Takes* `items` | That is all it learns | runs when you create one |
| [`.answer()`](../src/trust/models.py#L95) | Repeats it for every text<br>*Takes* `prompt`, `texts` | A surprisingly strong opponent | `evaluate` in evaluate.py |
| [`class WordCounts`](../src/trust/models.py#L99) | A very simple learner that counts words | Shows whether a language model is needed at all | `evaluate` in evaluate.py, `main` in cli.py |
| [`.__init__()`](../src/trust/models.py#L104) | Counts how often each word appears with each label<br>*Takes* `items` | This is all it learns, and it takes a moment | runs when you create one |
| [`._words()`](../src/trust/models.py#L111) | Lists the words in a text<br>*Takes* `text` | Used for learning and answering | `.__init__()`, `.answer()` |
| [`.answer()`](../src/trust/models.py#L114) | Picks the label whose words fit best<br>*Takes* `prompt`, `texts` | Also gives a confidence | `evaluate` in evaluate.py |

## privacy.py

Looks for personal information.

Each rule is a pattern, and three of them also have a sum that has to work out. A card number, a Medicare number and a tax file number all contain a check digit, so most other numbers are not flagged by mistake.

When you scan a file, you only see which kind of information is in which item. The information itself is never printed.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`_luhn()`](../src/trust/privacy.py#L9) | Does the sum that every real card number must pass<br>*Takes* `d` | Nine in ten ordinary long numbers fail it, so there are few false alarms | `RULES` |
| [`_tfn()`](../src/trust/privacy.py#L14) | Does the weighted sum that every Australian tax file number must pass<br>*Takes* `d` | About nine in ten ordinary nine-digit numbers fail it | `RULES` |
| [`_medicare()`](../src/trust/privacy.py#L18) | Does the weighted sum that every Medicare number must pass<br>*Takes* `d` | About 19 in 20 ordinary ten-digit numbers fail it | `RULES` |
| [`find()`](../src/trust/privacy.py#L32) | Lists emails, phone numbers and identity numbers in a text<br>*Takes* `text` | Runs before anything is sent | `ChatModel.answer` in models.py, `main` in cli.py |

## metrics.py

Every measurement, written out in full.

All formulas are written out and not taken from a library, so that you can follow them. The tests compare them with small examples that were worked out by hand.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`accuracy()`](../src/trust/metrics.py#L7) | Works out the share of right answers<br>*Takes* `truth`, `predicted` | Easy to understand, but it can look good while one label is missed completely | `evaluate` in evaluate.py, `main` in cli.py |
| [`macro_f1()`](../src/trust/metrics.py#L11) | Averages the score of each label<br>*Takes* `truth`, `predicted` | Rare labels count as much as common ones | `evaluate` in evaluate.py |
| [`interval()`](../src/trust/metrics.py#L21) | Shows how much a score could vary by chance<br>*Takes* `metric`, `truth`, `predicted`, `rounds=1000`, `seed=0` | A small test gives a wide range | `evaluate` in evaluate.py, `main` in cli.py |
| [`mcnemar()`](../src/trust/metrics.py#L28) | Tests whether two models really differ<br>*Takes* `truth`, `a`, `b` | Looks only at the items where they disagree | `evaluate` in evaluate.py |
| [`calibration_error()`](../src/trust/metrics.py#L39) | Compares how sure the model is with how often it is right<br>*Takes* `truth`, `predicted`, `confidence`, `bins=10` | A confident wrong answer is worse than an unsure one | `evaluate` in evaluate.py |
| [`kappa()`](../src/trust/metrics.py#L47) | Measures agreement beyond chance<br>*Takes* `a`, `b` | Used to compare an AI judge with people | `main` in cli.py |
| [`all_agree()`](../src/trust/metrics.py#L54) | Works out how many items get the same answer in every run<br>*Takes* `runs` | A model that changes its mind cannot be relied on | `evaluate` in evaluate.py |

## evaluate.py

Runs every test and compares the results with your requirements.

This file asks the model again and again: the normal prompt, the same prompt a second time, the other wordings, and the changed texts. It then compares the answers.

`checks` puts each result next to its limit. There are three possible outcomes and not two, because *not tested* is not the same as *passed*.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`typos()`](../src/trust/evaluate.py#L9) | Swaps two letters in some words<br>*Takes* `text`, `rng`, `share=0.1` | Real text contains mistakes | `evaluate` |
| [`evaluate()`](../src/trust/evaluate.py#L19) | Runs all the tests on one model<br>*Takes* `task`, `model`, `seed=0` | The main function of this project | `main` in cli.py |
| [`checks()`](../src/trust/evaluate.py#L62) | Turns results into pass, fail or not tested<br>*Takes* `require`, `r` | Missing evidence never counts as a pass | `evaluate` |
| [`verdict()`](../src/trust/evaluate.py#L91) | Sums it up in one sentence<br>*Takes* `result` | The first line of every report | `main` in cli.py, `markdown` in report.py |

## report.py

Writes a page that anyone can read.

The page is written for people who have to decide and do not program. It starts with the verdict, then shows the requirements, and only then the details.

At the end it names the principles that no test can answer, such as whether people can object to a decision.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`percent()`](../src/trust/report.py#L12) | Writes a number as a percentage, or "not measured" if there is none<br>*Takes* `x` | A missing result must never look like a zero | `markdown` |
| [`markdown()`](../src/trust/report.py#L16) | Writes the whole report: the verdict, every check and every score<br>*Takes* `task`, `r` | A person without technical knowledge can read it and decide | `main` in cli.py |

## cli.py

The commands you type.

Three commands: `run` tests a model, `scan` looks for personal information in a file, and `judge` compares an AI grader with people.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`main()`](../src/trust/cli.py#L16) | Runs a test, a privacy scan or a comparison with people | Never prints any private data that it finds | you, from the command line |

## Tests

Each test checks one promise that the code makes.

**[test_trust.py](../tests/test_trust.py)**

- F1 and accuracy by hand
- Interval contains the score and shrinks with more data
- Mcnemar by hand
- Calibration and kappa by hand
- Personal information
- Personal information is not sent to a remote model
- Reading replies
- Braces in the text are left alone
- Good model passes
- Gullible model fails on the planted instruction
- Missing evidence is not a pass
- Baselines
- Task with unknown labels is refused
