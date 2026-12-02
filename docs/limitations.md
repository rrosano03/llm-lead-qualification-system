# Limitations

The results are real and can be reproduced from the stored outputs, but they come from a small sample in a test environment. A reviewer should know about the following.

## Stated in the original submission (section 15)

| Limitation | Effect on results | Suggested treatment |
|---|---|---|
| Small sample: 12 cases × 3 runs, plus 6 holdout cases × 1 run | 100% on 36 runs is no guarantee of 100% in production. One case shifts a percentage by about 8 points | 100+ real, anonymized messages with an answer key written by two people |
| Generalization limitations of v2 in P1 | Revealed by the holdout (4/6 routes) | v3 with HYP7–HYP10 (H7–H10 in the original report; [roadmap](roadmap-v3.md)) |
| Answer key written by one person, revised once after v1 (A3 and E4 accept two deadline categories) | Some subjective judgment. According to the report, the revision changed no v1 number | Double annotation and an inter-annotator agreement measure |
| Model: Claude Haiku in isolated instances, with no control over sampling temperature | Variability through an API at temperature 0 may differ | Repeat through a production API with temperature 0 and schema-constrained output |
| Environment leakage: three v1 messages were signed with a company name that was in no input | Shows the model used context from outside the prompt. Did not occur in v2 | In production, API calls with no extra context, plus a validator for proper names not in the profile |
| Number validator uses exact digit matching | Numbers written as words ("fifteen minutes") would pass | Extend the rule to spelled-out numbers |
| Injection detection uses a pattern list | "SYSTEM:" (H5) was not flagged. The prompt-level defense held | More patterns, or a dedicated classifier |
| One message per lead, no conversation history | Leads who explain themselves over several messages are not covered | Concatenate recent messages at Stage 0 |
| P3 metrics measure form, not commercial effectiveness | An approved message may still convert poorly | A/B test in production on reply rate and meetings booked |

## Added while preparing this repository

- **How the model was called.** Calls went through an agent environment, with a framing instruction around each prompt ("You are taking part in a prompt evaluation experiment as the MODEL UNDER TEST…"), not through a direct API call. The framing is in every file under `experiment/jobs/`. The exact Claude Haiku model version was not recorded.
- **No latency or cost data.** The experiment did not measure latency or token cost per lead.
- **Holdout runs once per version.** The holdout has no measure of run-to-run variability.
- **Language.** The prompts, code and most test messages are in Portuguese. One English and one Spanish message were tested, so behavior in other languages was barely explored.
- **Two small inconsistencies in the original report.** The degraded-mode temperature accuracy (8/12 in the report, 9/12 in the artifact) and the stated definition of "correct lead" (the code does not include P3 approval). Both are documented in [chaos testing](robustness-chaos-testing.md) and the [evaluation report](evaluation-report.md). This repository uses the artifact values and the code's definition.
