# LLM Evaluation and Responsible AI Toolkit

Reusable tests that help a research team decide whether a language model is suitable for a task, and document the decision.

> **Status: planned.** This repo holds the design and roadmap. No code or results yet.

## Goal

Answer four questions about a model on a specific research task: Is it accurate? Is it consistent? Where does it fail? Is it appropriate for this data?

## Planned modules

| Module | What it measures |
|---|---|
| Accuracy | Task metrics with bootstrap confidence intervals |
| Reliability | Agreement across repeated runs and reworded prompts |
| Calibration | Whether stated confidence matches actual accuracy |
| Grounding | Unsupported statements in RAG answers |
| LLM-as-judge audit | Agreement between the judge model and human labels |
| Robustness | Prompt injection and out-of-scope inputs |
| Privacy | Detection of personal information before text leaves the machine |

## Roadmap

- [ ] Common interface for local and API models
- [ ] Task definition in YAML, with versioned datasets
- [ ] Metrics with confidence intervals and paired significance tests
- [ ] Judge audit using Cohen's kappa
- [ ] Automatic model card and evaluation report
- [ ] Regression checks in GitHub Actions
- [ ] Worked example on a public dataset

## Principles

- Report uncertainty, not a single score.
- Report cost and latency next to accuracy.
- State what was not tested.
- Map each report to Australia's AI Ethics Principles.
