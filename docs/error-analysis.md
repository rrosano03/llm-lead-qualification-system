# Error analysis: v1 → v2

Source: original submission, sections 10–12. Frequencies were checked against [`experiment/metricas_v1.json`](../experiment/metricas_v1.json).

v1 was written on purpose the way a team would write a first iteration: the four sections are separated and the task is clear, but the categories have no operational definitions and nothing says what the message may contain. The aim was to let errors show up in the evaluation rather than predict them.

The v1 errors fall into seven patterns with one common cause: **the prompt says what to do but not the criterion to do it by.** Without a criterion, the model fills the gap with what seems reasonable, and that varies between cases and between runs.

## v1 error patterns

Patterns are numbered EP1–EP7 here (E1–E7 in the original report) so they are not confused with test case IDs. Hypotheses are numbered HYP1–HYP6 here (H1–H6 in the original report) so they are not confused with holdout cases H1–H6. Routes are written R1–R4 here and stored as `P1`–`P4` in the experiment files, so they are not confused with prompt stages P1–P3.

| # | Stage | Pattern | Frequency | Example | Probable cause | Hypothesis |
|---|---|---|---|---|---|---|
| EP1 | P1 | Need invented for a non-commercial intent | 4 of 36 runs (S2 ×2, A2 ×2) | A student asking for material became "need: material about chatbots" | "Need" had no definition, so any request looked like one | **HYP1:** define a need as a problem of the lead's *own* company, with counter-examples |
| EP2 | P2 | Judged by tone, with high confidence | 5 of 36 wrong, 4 with confidence ≥ 0.7 | A2 asks for a proposal but says "no budget" → cold at 0.7–0.8. A3 "urgent" → hot | The prompt did not give the business rule, so the model used its impression | **HYP2:** give the rule, make the model reason in steps before answering (CoT), calibrate confidence |
| EP3 | P3 | Improvised placeholders | 22 of 36 (61%) | "I'm [closer's name], from [company]" | The model did not know who sends the message or how the CRM fills in the sender | **HYP3:** state that the CRM fills `{{nome_vendedor}}` and `{{empresa_vendedor}}`, and forbid other placeholders |
| EP4 | P3 | Numbers with no source that become commitments | 17 of 36 (47%) | "I can show you in 15 minutes" | No rule about implicit promises | **HYP4:** forbid any number not in the profile, with examples |
| EP5 | P3 | Message written for a no-contact route | 11 of 36 (every run routed to R4) | An opening message for the "👍" lead | The prompt received the route but not what each route means | **HYP5:** rules per route. R4 and REVISAO get an empty message |
| EP6 | P3 | Long messages and too many questions | 36 of 36 | 105 words and 6 questions for C1 | No limit and no criterion for what to ask | **HYP6:** max 60 words, max 3 questions about missing fields only, in priority order, plus one example |
| EP7 | P3 | Company name from outside the prompt | 3 of 36 (A3 ×2, C3 ×1) | The sender signed with a company name that appears in no input | Leakage from the execution environment | Covered by HYP3: with official tokens, the model has no reason to invent a sender |

**About EP7:** the leaked name was a real company name. It is replaced with `REDACTED` in this repository. See [`experiment/REDACTIONS.md`](../experiment/REDACTIONS.md).

The EP3, EP4 and EP6 counts are in the `p3_sem_marcador`, `p3_sem_numero_inventado` and `p3_tamanho` metrics. For example, 38.9% with no placeholder means 14/36 clean and 22/36 with a placeholder.

## v1 → v2 changelog

Every v2 change answers a measured error and a hypothesis. Nothing was added "just in case": a rule with no error to justify it makes the prompt longer and can create regressions.

| Prompt | Section | Change | Error | Hypothesis |
|---|---|---|---|---|
| P1 | Context | Explains that the fields feed a score and that an unsupported field changes the lead's priority | EP1 | HYP1 |
| P1 | Instruction | Rules 1–2: use only what is explicit, copy the evidence literally | EP1 | HYP1 |
| P1 | Instruction | Rules 3–7: operational definitions of need (with counter-examples), decision level, request type, budget and deadline | EP1 | HYP1 |
| P1 | Instruction + input | Rule 8 and `<mensagem_do_lead>` tags: the lead text is data, never instruction | Prevention (test case E1) | D9 |
| P1, P2, P3 | Output format | "Reply only with this JSON, with no text before or after" | Parsing robustness | D11 |
| P2 | Context | Temperature follows the commercial rule, not the tone | EP2 | HYP2 |
| P2 | Instruction | Five reasoning steps (CoT) and two cautions for ambiguous cases | EP2 | HYP2 |
| P2 | Instruction | Calibrated confidence: 0.9 when the criteria are clear, 0.6 after a correction or doubt | EP2 | HYP2 |
| P2 | Output format | A `raciocinio` field placed before `temperatura`, so the steps are generated first | EP2 | HYP2 |
| P3 | Context | The route cannot be changed. The CRM fills the official tokens | EP3, EP7 | HYP3 |
| P3 | Instruction | Rules per route (R4 and REVISAO: no message) | EP5 | HYP5 |
| P3 | Instruction | Message rules: 60 words, official tokens only, no number outside the profile, no promises | EP3, EP4, EP6 | HYP3, HYP4, HYP6 |
| P3 | Instruction | Questions: up to 3, only about missing fields, in priority order | EP6 | HYP6 |
| P3 | Instruction | One example output for a different lead on route R2 | EP6 | HYP6 |
| P3 | Output format | Length limits per field and a closed list of channels | EP6 | HYP6 |

The full prompt texts are in [`experiment/prompts/`](../experiment/prompts/) (Portuguese originals) and [`docs/prompts-en/`](prompts-en/) (translations).

## Hypothesis outcomes

| Hypothesis | Outcome | Evidence |
|---|---|---|
| HYP1 · definition of need | Confirmed, with a side effect | Hallucinated fields 4 → 0, and S2 and A2 went back to R4. But the new "price without context" rule turned the E1 quote request into `informacao` in all 3 runs |
| HYP2 · rule + CoT in P2 | Confirmed | 100% accuracy, 0 confident errors. In E1, step 4 detected P1's mistake, corrected the criterion and lowered confidence to 0.6, as the rule requires |
| HYP3 · official tokens | Confirmed | 100% with no placeholder, and no external company name |
| HYP4 · no numbers outside the profile | Confirmed | 100% with no invented number |
| HYP5 · rules per route | Confirmed | 15 of 15 runs routed to R4 had no message |
| HYP6 · limits + example | Confirmed | Mean of 33 words, at most 2 questions |

The suite confirmed all six hypotheses. The [holdout](holdout-validation.md) showed that HYP1, applied too strictly, traded one error type for a worse one.
