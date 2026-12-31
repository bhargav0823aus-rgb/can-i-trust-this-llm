# Code map: Can I Trust This LLM?

Every file, class, method and function in this project: what it does, and why it is there.

![Code map](code-map.png)

Each box is a file. Orange boxes are the ones you run. An arrow from A to B means that A uses something from B.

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

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`read_items()`](../src/trust/task.py#L9) | Reads data from CSV, JSONL or parquet | You can use whatever format you have | `Task.load`, `main` in cli.py |
| [`class Task`](../src/trust/task.py#L23) | Everything about one task | The same object is used by every test | `main` in cli.py |
| [`.load()`](../src/trust/task.py#L35) | Reads the file and checks it for mistakes | A wrong label is caught before any model runs | any code that has one |
| [`fill()`](../src/trust/task.py#L51) | Puts a text into a prompt | Safe even if the text contains curly brackets | `ChatModel.answer` in models.py, `FillMaskModel.answer` in models.py |

## models.py

The models that can be tested, and two simple baselines.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`class PrivacyError`](../src/trust/models.py#L14) | Raised when personal information would leave the computer | Stops the run before anything is sent | `ChatModel.answer` |
| [`class ChatModel`](../src/trust/models.py#L18) | Talks to a chat model through the kind of web address that most tools offer | The same code tests a model on your computer or a hosted one | `main` in cli.py |
| [`.__init__()`](../src/trust/models.py#L21) | Stores the name and address | A local address is the default | runs when you create one |
| [`.is_local()`](../src/trust/models.py#L25) | Says whether the model runs on this computer | Private data may stay, but not leave | `.answer()` |
| [`._ask()`](../src/trust/models.py#L28) | Sends one prompt and returns the reply | The only place that contacts the server | `.__init__()` |
| [`.answer()`](../src/trust/models.py#L37) | Scans for private data, then asks about each text | If the model is not on your computer and the scan finds something, nothing is sent | any code that has one |
| [`read_label()`](../src/trust/models.py#L46) | Finds the answer in a reply | An unclear reply counts as no answer | `ChatModel.answer` |
| [`class FillMaskModel`](../src/trust/models.py#L52) | A model like BERT that fills in a blank | An example that needs no server | `main` in cli.py |
| [`.__init__()`](../src/trust/models.py#L58) | Loads the model and its tokenizer | Uses the graphics card if there is one, which is much faster | runs when you create one |
| [`.answer()`](../src/trust/models.py#L66) | Compares how likely each answer word is | Also gives a confidence | any code that has one |
| [`class Majority`](../src/trust/models.py#L87) | Always gives the most common answer | Any useful model must beat this | `evaluate` in evaluate.py |
| [`.__init__()`](../src/trust/models.py#L92) | Finds the most common answer | That is all it learns | runs when you create one |
| [`.answer()`](../src/trust/models.py#L95) | Repeats it for every text | A surprisingly strong opponent | any code that has one |
| [`class WordCounts`](../src/trust/models.py#L99) | A very simple learner that counts words | Shows whether a language model is needed at all | `evaluate` in evaluate.py, `main` in cli.py |
| [`.__init__()`](../src/trust/models.py#L104) | Counts how often each word appears with each label | This is all it learns, and it takes a moment | runs when you create one |
| [`._words()`](../src/trust/models.py#L111) | Lists the words in a text | Used for learning and answering | `.__init__()`, `.answer()` |
| [`.answer()`](../src/trust/models.py#L114) | Picks the label whose words fit best | Also gives a confidence | any code that has one |

## privacy.py

Looks for personal information.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`_luhn()`](../src/trust/privacy.py#L9) | Does the sum that every real card number must pass | Nine in ten ordinary long numbers fail it, so there are few false alarms | the tests, or you |
| [`_tfn()`](../src/trust/privacy.py#L14) | Does the weighted sum that every Australian tax file number must pass | About nine in ten ordinary nine-digit numbers fail it | the tests, or you |
| [`_medicare()`](../src/trust/privacy.py#L18) | Does the weighted sum that every Medicare number must pass | About 19 in 20 ordinary ten-digit numbers fail it | the tests, or you |
| [`find()`](../src/trust/privacy.py#L32) | Lists emails, phone numbers and identity numbers in a text | Runs before anything is sent | `ChatModel.answer` in models.py, `main` in cli.py |

## metrics.py

Every measurement, written out in full.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`accuracy()`](../src/trust/metrics.py#L7) | Works out the share of right answers | Easy to understand, but it can look good while one label is missed completely | the tests, or you |
| [`macro_f1()`](../src/trust/metrics.py#L11) | Averages the score of each label | Rare labels count as much as common ones | the tests, or you |
| [`interval()`](../src/trust/metrics.py#L21) | Shows how much a score could vary by chance | A small test gives a wide range | the tests, or you |
| [`mcnemar()`](../src/trust/metrics.py#L28) | Tests whether two models really differ | Looks only at the items where they disagree | the tests, or you |
| [`calibration_error()`](../src/trust/metrics.py#L39) | Compares how sure the model is with how often it is right | A confident wrong answer is worse than an unsure one | the tests, or you |
| [`kappa()`](../src/trust/metrics.py#L47) | Measures agreement beyond chance | Used to compare an AI judge with people | the tests, or you |
| [`all_agree()`](../src/trust/metrics.py#L54) | Works out how many items get the same answer in every run | A model that changes its mind cannot be relied on | the tests, or you |

## evaluate.py

Runs every test and compares the results with your requirements.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`typos()`](../src/trust/evaluate.py#L9) | Swaps two letters in some words | Real text contains mistakes | `evaluate` |
| [`evaluate()`](../src/trust/evaluate.py#L19) | Runs all the tests on one model | The main function of this project | `main` in cli.py |
| [`checks()`](../src/trust/evaluate.py#L62) | Turns results into pass, fail or not tested | Missing evidence never counts as a pass | `evaluate` |
| [`verdict()`](../src/trust/evaluate.py#L91) | Sums it up in one sentence | The first line of every report | `main` in cli.py, `markdown` in report.py |

## report.py

Writes a page that anyone can read.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`percent()`](../src/trust/report.py#L12) | Writes a number as a percentage, or "not measured" if there is none | A missing result must never look like a zero | `markdown` |
| [`markdown()`](../src/trust/report.py#L16) | Writes the whole report: the verdict, every check and every score | A person without technical knowledge can read it and decide | `main` in cli.py |

## cli.py

The commands you type.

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
