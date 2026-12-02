# Roadmap: v3 and beyond

> **Not implemented.** Everything on this page was proposed in the original submission (sections 13–15) and has **not** been built, run or measured.

## v3 hypotheses

Hypotheses are numbered HYP7–HYP10 here (H7–H10 in the original report) so they are not confused with holdout cases H1–H6. Routes are written R1–R4 and stored as `P1`–`P4` in the experiment files, so they are not confused with prompt stages P1–P3.

These come from the [holdout](holdout-validation.md) errors (holdout cases H2 and H5), the E1 regression and the degraded-mode error on A3.

| ID | Where | Proposed change |
|---|---|---|
| HYP7 | P1 | Judge the request type by intent, not form: "Do you do demos?" = `demonstracao`. Add that example as a positive case |
| HYP8 | P1 | Define a need as a concrete customer-service problem **or goal** of the lead's own company ("automate support" and "an assistant for our units" count). Keep the S2 and A2 counter-examples |
| HYP9 | P2 | In step 4, check the message explicitly for a quote, proposal, meeting or demo request, even if the profile says otherwise. This is what saved E1 and was missing in H2 |
| HYP10 | Code | Safety guard: if the message contains request words ("demonstração", "proposta", "reunião", "orçamento") and the route is R4, raise it to R3. Cheap and deterministic, and it protects against the false negative whatever the prompt version |
| — | Code | When P1 falls back to rules, never route to R4. Send to R3 or REVISAO instead (from the degraded-mode A3 error) |

**Acceptance criterion proposed for v3:** keep 100% on the main suite and reach 6/6 on the holdout, running all 18 cases 3 times.

## Next steps, in the original report's order

1. Implement the HYP10 guard in code.
2. Write v3 of P1 and P2 (HYP7–HYP9), run the 18 cases 3 times, and accept only 100% on the suite and 6/6 on the holdout.
3. Run in shadow mode for two weeks: the system classifies, an SDR decides, and every disagreement becomes a new test case.
4. Measure cost and latency per lead through an API. v2 uses 3 calls per lead. v1 averaged about 3.7 because of repairs.
5. Consider ReAct for company-registry enrichment if the scope grows to include external data.
