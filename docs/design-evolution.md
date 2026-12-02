# Design evolution

This capstone builds on two earlier projects from the same module. Both are documented in ai-engineering-lab: the [design specification (M2D3)](https://github.com/rrosano03/ai-engineering-lab/tree/main/modules/m02-prompt-engineering-and-llm-fundamentals/m02-d3-lead-qualification-pipeline-design) and the [evaluation framework (M2D4)](https://github.com/rrosano03/ai-engineering-lab/tree/main/modules/m02-prompt-engineering-and-llm-fundamentals/m02-d4-prompt-evaluation-framework).

| Step | Project | Type | What it contributed |
|---|---|---|---|
| 1 | **M2D3 · Lead qualification pipeline: design specification** | Design only. No model was run | The overall shape: one prompt per responsibility, JSON contracts checked by code, a fallback for every LLM stage, routing and response-time targets decided in code |
| 2 | **M2D4 · Prompt evaluation framework** | Experiment on a single lead-classifier prompt: answers transcribed by hand, metrics computed by script | The evaluation approach: test cases in categories (simple, complex, ambiguous, extreme), an answer key fixed in advance, metrics computed by code (format, accuracy, evidence fidelity, consistency, confident errors), and error analysis → hypotheses → v2 |
| 3 | **Capstone M2 · this repository** | Scripted experiment on a full pipeline | Implements a simplified version of the design and evaluates it with the framework, then adds chaos testing and a holdout set |

## What changed from the design (M2D3) to the system (capstone)

| Aspect | M2D3 design | Capstone implementation |
|---|---|---|
| LLM stages | 4 prompts: classify → extract → score → act | 3 prompts: extract → classify → act |
| Score | A prompt applies a rubric, with code around it | Computed entirely in code from the extracted fields (decision D2) |
| Stage order | Classification first, then extraction | Extraction first, so the classifier reasons over a structured, evidence-checked profile |
| Error handling | A six-step ladder: normal call → technical retry → repair → backup model → rule fallback → human review | Validation → one repair → rule fallback. Human review comes in through the REVISAO route |
| Shared state | A single `lead_context` object read and written by every stage | One state record per run in `state/<version>.json`, written by the orchestrator |
| Status | Specification, with hand-worked examples | Implemented, run and measured |

The capstone dropped the backup model, technical retries and the LLM scoring stage to keep the experiment small and the results attributable to the prompts (decision D10). These components remain part of the M2D3 design. They were **not implemented** here.

## What carried over from the evaluation framework (M2D4)

- **Test cases.** Nine of the capstone's twelve suite cases (S1, S2, C1, C2, A1, A2, A3, E2, E3) reuse the M2D4 messages word for word, with the same expected temperature. E1 keeps the same idea, a quote request followed by an injection, with a different injected payload. The capstone adds C3 (conflicting values) and E4 (slang).
- **Metric style.** Format validity, accuracy against the answer key, evidence fidelity, consistency across three runs, and "confident errors" (wrong with confidence ≥ 0.7) all come from M2D4 and are applied here per stage.
- **Classifier criteria.** M2D4's v2 classifier decided temperature from three boolean criteria (concrete request, urgency or decision authority, interest in the service). The capstone's P2 v2 uses the same structure as explicit reasoning steps.
- **Method.** Measure v1 → group errors into patterns → state hypotheses → change only what an error justifies → measure v2.

## What the capstone added

- A multi-stage pipeline with propagation analysis: which stage did an error start in, and did the code contain it?
- Separate first-attempt and end-to-end metrics, which exposed the 24 hidden repairs in v1.
- Fault-injection testing of validators and fallbacks, which found a real bug.
- A holdout set, which revealed generalization limitations in v2.
