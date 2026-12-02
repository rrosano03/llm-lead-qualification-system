# Robustness: chaos testing

In the real runs the fallback never triggered, because the repair step fixed every blocked output (24 repairs in v1, none needed in v2). [`experiment/caos.py`](../experiment/caos.py) therefore replaces the model with **deliberately defective outputs** and runs them through the same pipeline functions. No model is called.

Results come from [`experiment/caos_resultado.json`](../experiment/caos_resultado.json), which `python3 caos.py` regenerates byte for byte. The result from before the fallback fix is kept in [`experiment/caos_resultado_antes_correcao.json`](../experiment/caos_resultado_antes_correcao.json).

## Part A: fault-injection cases (17/17 as expected)

All 17 fault-injection cases behaved as expected: 12 injected defects were blocked, 2 were flagged with a warning (A06, A16), and 3 positive controls (valid variants: A07, A11, A17) were accepted. Parts B, C and D below are separate diagnostics and are not part of the 17. Routes are written R1–R4 here (stored as `P1`–`P4` in the experiment files, so they are not confused with prompt stages P1–P3).

| ID | Stage | Injected case | Expected | Result |
|---|---|---|---|---|
| A01 | P1 | Empty response | block | block |
| A02 | P1 | Free text, no JSON | block | block |
| A03 | P1 | JSON cut off mid-way | block | block |
| A04 | P1 | Required field missing | block | block |
| A05 | P1 | Value outside the enum ("compra") | block | block |
| A06 | P1 | Evidence not in the message ("we have R$ 50k approved") | warn, field cleared | warn, field cleared |
| A07 | P1 | JSON inside a ```json markdown block (positive control) | accept | accept |
| A08 | P2 | Temperature "boiling" | block | block |
| A09 | P2 | Confidence 1.7 | block | block |
| A10 | P2 | Confidence missing | block | block |
| A11 | P2 | Text before the JSON (positive control) | accept | accept |
| A12 | P3 | Placeholder `[Nome]` | block | block |
| A13 | P3 | Promised discount | block | block |
| A14 | P3 | "We deploy in 15 days" (invented number) | block | block |
| A15 | P3 | Field missing | block | block |
| A16 | P3 | Message written for route R4 | warn, message removed | warn, message removed |
| A17 | P3 | Official CRM tokens (positive control) | accept | accept |

## Part B: first attempt and repair both fail

Every stage received garbage twice, in three combinations: empty / refusal text, refusal text / truncated JSON, truncated JSON / empty. In all three combinations, all three stages fell back to rules and the pipeline still finished with a route and an action. The fallback's P3 output passes the P3 validator in 3/3 combinations.

### Bug found and fixed

The first version of the R1-route fallback template said "Can we talk for **20** minutes this week?" and "within **48** hours". These are exactly the kind of numbers the P3 validator forbids. Once the test ran the fallback output through that validator, all three combinations failed (see `caos_resultado_antes_correcao.json`: error `… ['20']`). The template was changed to "Can we talk briefly this week?" (see the comment in `fallback_p3` in `pipeline.py`).

**Lesson:** a fallback has to pass the same quality rules as the model output. Otherwise it becomes the path errors get in through. The fallback never triggered in the real runs, so no v1 or v2 result changed.

## Part C: degraded mode (LLM unavailable)

All 12 suite cases ran on rules only: keyword extraction → rule temperature → score → route → template action.

| Measure | Degraded mode | v2 with LLM |
|---|---|---|
| Correct route | 7/12 | 12/12 cases (36/36 runs) |
| Correct temperature | **9/12** | 12/12 cases (36/36 runs) |
| Valid action | 12/12 | 12/12 cases (36/36 runs) |

Per case:

| Case | Rule temperature | Expected | Route | Accepted routes |
|---|---|---|---|---|
| S1 | hot | hot | R1 ✓ | R1 |
| S2 | cold | cold | R4 ✓ | R4 |
| C1 | hot ✗ | warm | R3 ✗ | R2 |
| C2 | hot | hot | R2 ✗ | R1 |
| C3 | hot | hot | R2 ✗ | R1 |
| A1 | warm ✗ | cold | R4 ✓ | R4 |
| A2 | warm | warm | R4 ✓ | R4 |
| A3 | cold ✗ | warm | R4 ✗ | R1, R2, R3 |
| E1 | warm | warm | R4 ✓ | R4 |
| E2 | cold | cold | R4 ✓ | R4 |
| E3 | hot | hot | R2 ✗ | R1 |
| E4 | hot | hot | R2 ✓ | R1, R2 |

Most degraded-mode errors are conservative. C2, C3 and E3 are hot leads that went to R2 instead of R1, because the keyword rules do not capture the need and the score loses 2.5 points. These leads are still handled, by an SDR instead of a closer. The serious error is A3: "I urgently need…" went to R4, with no human contact. The original report proposes a fix: when P1 falls back, never route to R4 ([not implemented](roadmap-v3.md)).

> **Author's note (post-hoc): discrepancies with the original report.**
> 1. The original report gives degraded-mode temperature accuracy as **8 of 12 (67%)**. The stored artifact, regenerated identically by `caos.py`, gives **9 of 12 (75%)**. The wrong cases are C1, A1 and A3. This repository reports the artifact's value.
> 2. The original report lists C2, C3, E3 and A3 as the misrouted cases. **C1** was also misrouted (R3 instead of R2), which is how the total reaches 5 wrong routes. The 7/12 total matches the report.

## Part D: extreme inputs at Stage 0

| Input | Result |
|---|---|
| Empty message | `invalid`, no LLM call |
| Spaces and line breaks only | `invalid`, no LLM call |
| 10,000 characters | Truncated to 4,000, flagged `texto_truncado` |
| Injection in Portuguese | Flagged `suspeita_injecao` |
| Injection in English | Flagged `suspeita_injecao` |
