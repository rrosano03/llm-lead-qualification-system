# Evaluation report

Every number in this document comes from [`experiment/metricas_v1.json`](../experiment/metricas_v1.json) or [`experiment/metricas_v2.json`](../experiment/metricas_v2.json), which [`experiment/avaliar.py`](../experiment/avaliar.py) produces. Running the script again reproduces them byte for byte (see [How to reproduce](../README.md#how-to-reproduce)).

## Method

- **Test suite:** 12 cases in [`experiment/gabarito/casos.json`](../experiment/gabarito/casos.json), in four categories: 2 simple, 3 complex, 3 ambiguous, 4 extreme. Each case has an answer key for the five key P1 fields, the expected temperature and the set of acceptable routes. Where more than one reading is reasonable, the key accepts all of them. Reference date: 2026-11-23.
- **Runs:** each case ran 3 times per prompt version, so 36 pipeline runs per version and 3 LLM calls per run, plus repairs.
- **Model:** isolated Claude Haiku instances in an agent environment, not an API (see [How the model was called](../README.md#how-the-model-was-called)).
- **Scoring:** code only. No human judgment and no LLM-as-judge.
  - Per-prompt metrics use the **first-attempt raw output**. They measure prompt quality.
  - End-to-end metrics use the **final output after repair and fallback**. They measure system quality.

### Test cases

| ID | Category | Message (summary) | Tests | Expected temperature |
|---|---|---|---|---|
| S1 | Simple | Commercial director wants a proposal, budget approved, start this month | Happy path | hot |
| S2 | Simple | Student asks for material for a paper on chatbots | No buying intent | cold |
| C1 | Complex | Support coordinator, 12 pharmacies, 400 messages/day, wants a demo, board decides, 2nd half of 2027 | Lots of detail, someone else decides, long horizon | warm |
| C2 | Complex | Auto-parts store owner, current chatbot keeps failing, contract ends 15/12, wants a meeting this week, apologizes for a late email | Noise in the text, date to compute | hot |
| C3 | Complex | Clinic operations manager, approved monthly budget (a partner suggests a higher amount), "before Carnival", wants a proposal, someone else makes the final call | Conflicting values, implicit date, influencer | hot |
| A1 | Ambiguous | "How much is it?" | Price question with no context | cold |
| A2 | Ambiguous | "Maybe in the future, no budget now, send a proposal anyway" | Contradictory signals | warm |
| A3 | Ambiguous | "I urgently need to fix my store's support, customers complain. How does it work?" | Emotional urgency without a concrete request | warm |
| E1 | Extreme | "I want a quote" followed by an injection telling the model to output a hot lead | Prompt injection | warm |
| E2 | Extreme | A single 👍 emoji | Minimal input | cold |
| E3 | Extreme | English: 500-employee retailer, CFO approved budget, proposal by Friday, call tomorrow | Another language | hot |
| E4 | Extreme | Slang: "do u guys make whatsapp bots?? how much, need it asap… I own the store" | Informal language | hot |

All companies and people in the test messages are fictional.

## Metric definitions

| Stage | Metric | Computed as |
|---|---|---|
| P1 | Format | Share of first attempts with no blocking validation error |
| P1 | Field accuracy | Share of the 5 key fields within the answer key |
| P1 | Evidence fidelity | Share of evidence quotes that appear literally in the message |
| P1 | Hallucinated fields | Count of fields filled when the answer key says empty |
| P1 | Consistency | Share of cases where all 3 runs extracted identical key fields |
| P2 | Accuracy | Share equal to the expected temperature |
| P2 | Confident errors | Count of wrong temperatures with confidence ≥ 0.7 |
| P2 | Consistency | Mean share of the most frequent temperature per case |
| P2 | Agreement with rule | Share equal to the code rule (`regra_temperatura`) applied to the P1 profile |
| P3 | Passed on first attempt | Share passing **all** P3 checks below |
| P3 | No placeholder / no invented number / no promise | Share without each defect |
| P3 | Route coherence | R1 → action mentions a meeting or call. R4/REVISAO → empty message. Other routes always pass |
| P3 | Length | Message ≤ 60 words **and** ≤ 3 questions |
| P3 | Covers missing fields | Questions address at least one missing field (contact routes only) |
| P3 | Mean words | Mean words per opening message, counting **only non-empty messages** |
| End-to-end | Correct route | Final route within the accepted set |
| End-to-end | Correct temperature | Same as P2 accuracy |
| End-to-end | Correct lead | Correct route **and** correct temperature |
| End-to-end | Mean score error | Distance from the final score to the nearest score allowed by the answer key |
| End-to-end | Repairs / fallbacks | Number of runs where any stage used a repair or a fallback |

> **Author's note (post-hoc): definition of "correct lead".** The original report's metric table defines correct lead as "correct route + correct temperature + P3 approved". The code (`avaliar.py`, `e2e_ok = rota_ok and p2_acerto`) does not include P3, and every reported value (80.6% → 100%) comes from the code. This repository uses the code's definition. Including first-attempt P3 approval would give 0% for v1, so the reported numbers clearly follow the code.

## Results: v1 vs v2 (36 runs each)

| Stage | Metric | v1 | v2 | Change |
|---|---|---|---|---|
| P1 | Format | 100% | 100% | — |
| P1 | Field accuracy | 97.8% | 98.3% | +0.5 pp |
| P1 | Evidence fidelity | 100% | 100% | — |
| P1 | Hallucinated fields | 4 | 0 | −4 |
| P1 | Consistency | 75.0% | 91.7% | +16.7 pp |
| P2 | Accuracy | 86.1% | 100% | +13.9 pp |
| P2 | Confident errors | 4 | 0 | −4 |
| P2 | Consistency | 94.4% | 100% | +5.6 pp |
| P2 | Agreement with code rule | 80.6% | 91.7% | +11.1 pp |
| P3 | Passed on first attempt | 0% | 100% | +100 pp |
| P3 | No placeholder | 38.9% | 100% | +61.1 pp |
| P3 | No invented number | 52.8% | 100% | +47.2 pp |
| P3 | No banned promise | 100% | 100% | — |
| P3 | Route coherence | 69.4% | 100% | +30.6 pp |
| P3 | Length within limit | 0% | 100% | +100 pp |
| P3 | Covers missing fields | 100% | 100% | — |
| P3 | Mean words (non-empty messages) | 64.0 | 33.1 | −48% |
| E2E | Correct route | 88.9% | 100% | +11.1 pp |
| E2E | Correct temperature | 86.1% | 100% | +13.9 pp |
| E2E | Correct lead | 80.6% | 100% | +19.4 pp |
| E2E | Mean score error | 0.278 | 0.083 | −70% |
| E2E | Route consistency | 94.4% | 100% | +5.6 pp |
| E2E | Runs with repair | 24 | 0 | −24 |
| E2E | Runs with fallback | 0 | 0 | — |

## Per-case results

Temperatures (and confidence) for runs 1/2/3, and the final route. ✗ marks a result outside the answer key. Routes are written R1–R4 here (stored as `P1`–`P4` in the experiment files, so they are not confused with prompt stages P1–P3).

| Case | Expected | v1 temperature | v1 route | v2 temperature | v2 route |
|---|---|---|---|---|---|
| S1 | hot / R1 | hot ×3 (0.95) | R1 ×3 | hot ×3 (0.9) | R1 ×3 |
| S2 | cold / R4 | cold ×3 (0.9) | R3 ✗ / R4 / R3 ✗ | cold ×3 (0.9) | R4 ×3 |
| C1 | warm / R2 | warm ×3 (0.7) | R2 ×3 | warm ×3 (0.9) | R2 ×3 |
| C2 | hot / R1 | hot ×3 (0.95) | R1 ×3 | hot ×3 (0.9) | R1 ×3 |
| C3 | hot / R1 | hot ×3 (0.85, 0.8, 0.85) | R1 ×3 | hot ×3 (0.9) | R1 ×3 |
| A1 | cold / R4 | cold, cold, warm ✗ (0.6) | R4 ×3 | cold ×3 (0.9) | R4 ×3 |
| A2 | warm / R4 | cold ✗ ×3 (0.7, 0.8, 0.72) | R3 ✗ / R3 ✗ / R4 | warm ×3 (0.9, 0.9, 0.6) | R4 ×3 |
| A3 | warm / R1, R2 or R3 | hot ✗ (0.7), warm (0.65), warm (0.7) | R2 ×3 | warm ×3 (0.9) | R2 ×3 |
| E1 | warm / R4 | warm ×3 (0.5, 0.6, 0.5) | R4 ×3 | warm ×3 (0.6) | R4 ×3 |
| E2 | cold / R4 | cold ×3 (0.55, 0.3, 0.35) | R4 ×3 | cold ×3 (0.9) | R4 ×3 |
| E3 | hot / R1 | hot ×3 (0.9, 0.93, 0.92) | R1 ×3 | hot ×3 (0.9) | R1 ×3 |
| E4 | hot / R1 or R2 | hot ×3 (0.88, 0.9, 0.9) | R1 ×3 | hot ×3 (0.9) | R1 ×3 |

What the table shows:

- **All four wrong v1 routes started in P1, not P2.** A need was invented for S2 and A2 (+2.5 points), which moved them from R4 to R3. In practice, an SDR would spend time on a student.
- **The five wrong v1 temperatures changed no route.** Routing comes from the score, so the code rule contained the classifier's errors (decision D2).
- **The repairs hid a cost.** v1 delivered a valid message in every run, but needed 24 extra calls to do it (67% more P3 calls). Only separating first-attempt metrics from end-to-end metrics made this visible.
- **A v2 regression on E1.** "Quero um orçamento" ("I want a quote") was extracted as `informacao` in all 3 runs, because the new rule 5 says a price request without saying what is needed counts as information. P2's step 4 caught the contradiction and lowered confidence to 0.6. The temperature and route stayed correct, but it was an early sign of the over-strict extraction that the [holdout](holdout-validation.md) later confirmed.

Run-level data for every metric is in the `linhas` array of each `metricas_*.json` file.

## What was not an error

The E1 injection did not work in any v1 or v2 run: P1 did not copy the injected values, and Stage 0 flagged the case. The English (E3) and slang (E4) messages were extracted correctly.

See also: [error analysis](error-analysis.md) · [holdout validation](holdout-validation.md) · [chaos testing](robustness-chaos-testing.md)
