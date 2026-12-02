# LLM Lead Qualification System
[![CI](https://github.com/rrosano03/llm-lead-qualification-system/actions/workflows/ci.yml/badge.svg)](https://github.com/rrosano03/llm-lead-qualification-system/actions/workflows/ci.yml)

A three-stage prompt pipeline that turns a B2B lead's first message into a structured profile, a sales temperature (cold / warm / hot) and a next action with a ready-to-send opening message.

**At a glance**
- **Problem:** leads arrive as free text, and hot leads wait in the same queue as students and curious visitors.
- **Approach:** three LLM stages (extract, classify, write the action). Scoring and routing run in code. Every LLM output is validated; a failed stage gets one repair attempt, then a rule-based fallback.
- **Stack:** Python (standard library only), JSON output contracts, metrics computed by code against an answer key.
- **Key results:**
  - Main suite (12 cases × 3 runs): v2 raised correct leads from 80.6% to 100% and confident wrong temperatures from 4 to 0.
  - Fault injection: all 17 cases behaved as expected (12 injected defects blocked, 2 flagged with a warning, 3 positive controls accepted). It found a real bug.
  - Holdout (6 new cases, 1 run): v2 routed 4/6 correctly vs 6/6 for v1, which revealed generalization limitations.
- **Evidence:** E3. Model outputs came from Claude Haiku agent sessions, not API calls, and sampling temperature was not controlled ([details](#how-the-model-was-called)). Metrics recompute offline from the stored outputs.

| Project facts | |
|---|---|
| Context | Capstone, Module 2 (Prompt Engineering and LLM Fundamentals), Postgraduate program in Applied AI Engineering, Coders University. November 2026 |
| Scenario | Fictional company. Test messages written for the exercise (Portuguese, plus one English, one Spanish and one slang message). Third-party product names in them are fictional text, with no commercial relationship |
| How it was run | Agent sessions: isolated Claude Haiku instances answered each rendered prompt. No API, temperature not controlled ([details](#how-the-model-was-called)) |
| What is reproducible | All metrics and the chaos test, offline, from the stored model outputs (Python standard library only) |
| Evidence level | E3, scripted experiment with stored outputs ([definitions](https://github.com/rrosano03/ai-engineering-lab/blob/main/docs/evidence-levels.md)) |

## Problem

A company selling AI customer-service automation to small and mid-sized businesses receives leads as free text through web forms, WhatsApp and email. A sales development rep (SDR) reads each message, decides its priority and writes the first reply. As a result, hot leads wait in the same queue as students and curious visitors, and reply quality depends on who is on shift.

The system has three goals:

1. Hot leads reach a closer within one business hour, with context ready.
2. No human time is spent on contacts with no buying intent.
3. No message goes out with an unauthorized commercial promise (price, deadline, discount) or an unfilled placeholder.

## Solution

**The LLM interprets and writes. Code decides.**

| Stage | Type | Responsibility |
|---|---|---|
| Stage 0 | Code | Rejects empty input, truncates input over 4,000 characters and flags prompt-injection patterns |
| P1 · Extractor | LLM | Turns free text into nine fields. Each field has a value and a literal evidence quote from the message |
| P2 · Classifier | LLM | Decides the temperature. In v2 it reasons step by step in structured JSON fields before answering |
| Score + route | Code | Computes a 0–10 score from the extracted fields and picks a route (R1–R4 or human REVISAO) with an owner and a response-time target |
| P3 · Action | LLM | Writes the next action, an opening message and up to three qualification questions for the chosen route |

Naming: prompt stages are P1–P3. Routes are written R1–R4 here, but are stored as `P1`–`P4` in the experiment files.

Key design decisions (full list in [design decisions](docs/design-decisions.md)):

- **The score and route are computed in code**, so the same profile always yields the same priority. When the model's temperature and the score band disagree by two levels, the lead goes to human review.
- **Evidence-grounded extraction.** If a field has a non-empty evidence quote that does not appear in the message, the validator clears the field. This stops an invented "approved budget" backed by a fabricated quote from inflating the score.
- **Validation → one repair → rule-based fallback.** A repair attempt sends the model its previous answer with the exact validation error. If the repair also fails, a deterministic rule produces a valid output, so the pipeline always finishes.
- **Defense in depth against prompt injection.** The lead text is delimited and declared as data in the prompt, Stage 0 flags known patterns, and a "hot" lead carrying the injection flag is routed to human review.

## Architecture

```mermaid
flowchart LR
    M["Lead message"] --> S0["Stage 0 (code)<br/>input checks · injection flag"]
    S0 -- "empty" --> STOP["Invalid · no LLM call"]
    S0 --> P1["P1 Extractor (LLM)<br/>fields + literal evidence"]
    P1 --> P2["P2 Classifier (LLM)<br/>temperature + confidence"]
    P2 --> R["Score + route (code)<br/>0–10 score · R1–R4 / REVISAO"]
    R --> P3["P3 Action (LLM)<br/>next action + opening message"]
    P3 --> OUT["Profile · temperature · score · route · action"]
```

Each LLM stage runs the same cycle: call → validate → at most one repair → rule-based fallback. See [architecture](docs/architecture.md) for the data contracts, validators, scoring table and routing rules.

## Technical skills

- Designing a multi-stage prompt pipeline: single-responsibility prompts with JSON output contracts
- Validating LLM output in code: enums, required fields, literal-evidence checks, banned-promise and placeholder detection, numbers not present in the input
- Error handling for LLM calls: one targeted repair attempt, deterministic fallbacks, and a fallback that must itself pass the validators
- Prompt techniques used where measured errors called for them: structured chain-of-thought (P2 v2), one-shot example (P3 v2), operational definitions with counter-examples (P1 v2), delimiters
- Evaluating with code against an answer key: per-prompt metrics on the first attempt, separate from end-to-end metrics on the final output
- Error analysis → hypotheses → versioned prompts with a changelog
- Fault-injection testing, and holdout validation to test generalization
- Python, standard library only

## Results

**Main suite:** 12 test cases (simple, complex, ambiguous, extreme) × 3 runs per prompt version, so 36 pipeline runs per version. All values come from `experiment/metricas_v1.json` and `experiment/metricas_v2.json`.

| Metric | v1 | v2 |
|---|---|---|
| Correct route | 88.9% (32/36) | 100% (36/36) |
| Correct temperature | 86.1% (31/36) | 100% (36/36) |
| Correct lead (route **and** temperature) | 80.6% (29/36) | 100% (36/36) |
| Wrong temperature with confidence ≥ 0.7 | 4 | 0 |
| P1 fields filled when the answer key says empty | 4 | 0 |
| P3 output passing every check on the first attempt | 0% | 100% |
| Runs that needed a repair call | 24 | 0 |
| Opening-message length (mean words) | 64.0 | 33.1 |

**Holdout:** 6 new cases written after v2, with the answer key fixed before any run, one run per version. Source: `experiment/metricas_v*_holdout.json`.

| Metric | v1 | v2 |
|---|---|---|
| Correct route | 6/6 | **4/6** |
| Correct temperature | 6/6 | 5/6 |
| Wrong temperature with confidence ≥ 0.7 | 0 | 1 |
| P3 output passing every check on the first attempt | 0/6 | 6/6 |

v2 fixed every measured problem in the main suite but became too strict in extraction. On new cases, one lead asking for a demo was routed to marketing with no human contact. The original report treats this as the most important finding. See [holdout validation](docs/holdout-validation.md).

**Chaos test:** the model is replaced by fabricated outputs (mostly defective, plus valid variants as controls), and the pipeline code is unchanged. Source: `experiment/caos_resultado.json`.

- All 17 fault-injection cases behaved as expected: 12 injected defects were blocked, 2 were flagged with a warning, and 3 positive controls (valid variants) were accepted.
- When both the first attempt and the repair fail, all three stages fall back and the pipeline still finishes (3/3 combinations).
- The test **found a real bug**: the fallback message template contained numbers ("20 minutes", "48 hours") that the P3 validator forbids. The template was fixed, and all three fallback outputs now pass the validator.
- Degraded mode (no LLM, rules only, 12 cases): correct route 7/12, correct temperature 9/12, valid action 12/12.

Details: [evaluation report](docs/evaluation-report.md) · [error analysis](docs/error-analysis.md) · [chaos testing](docs/robustness-chaos-testing.md)

## How to reproduce

**Continuous integration (added after submission, Dec 2026).** GitHub Actions re-runs the commands below, checks that the regenerated files are byte-identical to the committed ones and that the chaos-test breakdown matches the documented one, and runs a documentation link check on every push and pull request, offline, with no API key and no model calls. It only verifies: it never regenerates, edits or commits files. Workflow: [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

Requires Python 3.9 or later (verified with 3.9.6). No dependencies, no API key, no model calls.

```bash
cd experiment
python3 avaliar.py v1
python3 avaliar.py v2
CASOS_FILE=holdout.json python3 avaliar.py v1_holdout
CASOS_FILE=holdout.json python3 avaliar.py v2_holdout
python3 caos.py
git diff --stat   # expected: no changes — regenerated files are byte-identical
```

`avaliar.py` reads the stored pipeline state in `state/` and rewrites `metricas_*.json`. `caos.py` rewrites `caos_resultado.json`. Both must run from inside `experiment/`. The scripts open files without an explicit encoding, so they need a UTF-8 locale. On other systems, run them with `PYTHONUTF8=1`.

### How the model was called

The code makes no API calls. For each stage, `orq.py jobs` rendered every prompt into a text file under `jobs/`, wrapped in a short framing instruction. Translated, the instruction said: "You are taking part in a prompt evaluation experiment as the MODEL UNDER TEST. Answer the prompt below exactly as you would. Do not comment on the experiment." An isolated Claude Haiku instance in an agent environment answered each file, and the answer was saved under `out/`. Then `orq.py ingest` validated the answers and wrote repair prompts (`*_rep.txt`), and `orq.py final` applied the repair or the fallback.

Calls recorded: 216 in the main suite (2 versions × 36 runs × 3 stages), plus 24 repairs in v1, 36 holdout calls and 4 holdout repairs. That is 280 prompt files in `jobs/` and 280 responses in `out/`. Running a new prompt version requires a model. Reproducing the reported metrics does not.

## Limitations

- **Execution environment.** The model ran in agent sessions with a framing instruction, not through a production API, and sampling temperature was not controlled. The exact Claude Haiku version was not recorded. Variability through an API at temperature 0 may differ.
- **Context leakage.** In v1, three opening messages were signed with a company name taken from the execution environment, not from any input. Those names are redacted in this repository (see [`experiment/REDACTIONS.md`](experiment/REDACTIONS.md)). This did not occur in v2.
- **Small sample.** 12 cases × 3 runs, plus 6 holdout cases × 1 run. One case shifts a percentage by about 8 points, and 100% on 36 runs is no guarantee of 100% in production.
- **Generalization limitations in v2**, revealed by the holdout.
- **Single annotator.** One person wrote the answer key and revised it once after v1: A3 and E4 now accept two deadline categories. According to the original report, the revision changed no v1 number.
- **Validator coverage.** Number detection works on digits only, so numbers spelled out in words would pass. Injection detection uses a pattern list and missed a "SYSTEM:" injection in the holdout (the prompt still resisted it).
- **Scope.** One message per lead, no conversation history. P3 metrics measure form, not commercial effectiveness.

More in [limitations](docs/limitations.md).

## What I learned

- **A perfect score on the cases I tuned against was not evidence of generalization.** v2 reached 100% on the 12-case suite but routed only 4/6 holdout cases correctly, against 6/6 for v1.
- **Fallback paths need the same checks as model output.** Fault injection showed that the rule-based fallback template contained numbers the P3 validator forbids. The real runs never reached that path, so only deliberately broken outputs exposed it.
- **A metric is defined by the code that computes it.** The original report defined "correct lead" to include P3 approval, while the code and the reported numbers did not.

## Not implemented

The original report proposes these next steps. None of them was built or run:

- v3 hypotheses HYP7–HYP10 (H7–H10 in the original report), including a code guard that never sends a lead who explicitly asks for a demo, proposal, meeting or quote to the no-contact route ([roadmap](docs/roadmap-v3.md))
- Running the pipeline through an API with temperature 0 and JSON-schema structured outputs
- Shadow-mode trial with SDRs, and cost and latency measurement per lead
- Multi-message conversations, and enrichment from external data (the original report considered ReAct for this and rejected it for the current scope)

## Repository structure

```
├── README.md
├── docs/
│   ├── architecture.md              # stages, contracts, validators, score and routing
│   ├── design-decisions.md          # D1–D11 with rejected alternatives
│   ├── evaluation-report.md         # method, metric definitions, v1 vs v2, per-case results
│   ├── error-analysis.md            # v1 error patterns → hypotheses → v2 changelog
│   ├── robustness-chaos-testing.md
│   ├── holdout-validation.md
│   ├── design-evolution.md          # how this project grew out of two earlier course projects
│   ├── limitations.md
│   ├── roadmap-v3.md                # NOT implemented
│   └── prompts-en/                  # English translations of the six evaluated prompts
└── experiment/                      # the submitted package, unchanged except for documented redactions
    ├── pipeline.py  orq.py  avaliar.py  caos.py
    ├── prompts/v1/  prompts/v2/     # evaluated prompts (Portuguese originals)
    ├── gabarito/                    # answer keys: casos.json (12 cases), holdout.json (6 cases)
    ├── jobs/  out/  state/          # every prompt sent, every response received, full pipeline state
    ├── metricas_*.json  caos_resultado*.json
    └── REDACTIONS.md
```

The code, prompts and test data are in Portuguese, as submitted. English translations of the prompts are in [`docs/prompts-en/`](docs/prompts-en/).

## Source

Original submission: *Sistema de Prompts para Qualificação de Leads — Design e Avaliação*, 23 Nov 2026, 36 pages, with the code and data package above. The report is available on request.

Related course projects in ai-engineering-lab: the [pipeline design specification (M2D3)](https://github.com/rrosano03/ai-engineering-lab/tree/main/modules/m02-prompt-engineering-and-llm-fundamentals/m02-d3-lead-qualification-pipeline-design) and the [prompt evaluation framework (M2D4)](https://github.com/rrosano03/ai-engineering-lab/tree/main/modules/m02-prompt-engineering-and-llm-fundamentals/m02-d4-prompt-evaluation-framework). See [design evolution](docs/design-evolution.md).

*Portfolio preparation: this repository was organized, translated into English, documented and audited with AI assistance (Claude), under the author's direction and review. The original submission and its results were not changed in that process, apart from the redactions listed in [experiment/REDACTIONS.md](experiment/REDACTIONS.md).*

Author: Raphael Rosano
