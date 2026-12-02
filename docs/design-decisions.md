# Design decisions

The guiding principle: **the LLM interprets and writes, and code decides.** Everything that is a business rule (score, route, response-time target) lives in Python, where it is deterministic, testable and auditable.

Source: original submission, section 3.

| # | Decision | Why | Rejected alternative | Why rejected |
|---|---|---|---|---|
| D1 | Three chained prompts (extract → classify → act) | Each stage has a verifiable output, so an error can be traced to the stage where it started | One prompt doing everything | Errors mix together, and no part can be measured or fixed on its own |
| D2 | Score and route computed in code | A business rule must not vary between runs. The same profile always yields the same score | Asking the LLM for the score | It would vary between runs and could not be audited |
| D3 | P1 returns a value **and** a literal evidence quote per field | Code can check for hallucination: if a quote is given and is not in the message, the field is cleared | Trusting the extracted value | An invented field (e.g. "approved budget") raises the score and wastes closer time |
| D4 | Categorical fields use closed lists (enums) | Simple validation and an unambiguous score | Free text ("budget: some") | Would need a second interpretation step |
| D5 | P2 uses structured chain-of-thought (v2) | The class depends on three combined criteria. Generating intermediate steps before the answer helps multi-step reasoning (Wei et al., 2022). The steps are JSON fields, so they can be audited | Asking for the answer only (v1) | In v1 the model judged by tone: 4 wrong answers with confidence ≥ 0.7 |
| D6 | ReAct not used | ReAct (Yao et al., 2022) interleaves reasoning with tool calls. Here all the information is in the message, so a tool would only add latency and failure points | ReAct with company-registry or website lookup | Makes sense for a future version with data enrichment, not for this scope |
| D7 | LLM temperature cross-checked against the score band | Two independent sources. A two-level disagreement goes to human review | Using only one of them | No way to detect when one of them is wrong |
| D8 | Validation → one repair → rule-based fallback for every LLM stage | The repair gives the model the exact error. The fallback guarantees the pipeline always ends with a valid output | Retrying until it works | Unbounded cost and latency, and the error may be systematic |
| D9 | Lead message treated as data: delimited by tags, with injection detection in Stage 0 | Defense in layers: the prompt instructs, the code flags, and the routing rule blocks a suspicious "hot" lead | Prompt instruction only | A single layer fails silently |
| D10 | Same pipeline code for v1 and v2 | The measured difference comes only from the prompts | Changing code and prompts together | The improvement could not be attributed to either |
| D11 | Temperature 0 and JSON-only output **(production recommendation)** | Less variation and easier parsing. Structured outputs with a schema are recommended when the answer feeds code | Free-text output | Fragile parsing |

**D11 was not applied in the experiment.** The runs used agent sessions without sampling-temperature control or schema enforcement (see [limitations](limitations.md)). In the experiment, v2 asked for JSON only, and code parsed and validated the answers.

## Why the four-part prompt structure

Every prompt has four labeled sections: **Context**, **Instruction**, **Input data** and **Output format**, following the elements of a prompt described in the Prompting Guide. Because the parts are separate, one can change without touching the others. Most v2 changes went into the Instruction section only (see the [changelog](error-analysis.md#v1--v2-changelog)).

## One code change before v1 was measured

According to the original report, one code change was made before v1 was measured: the P3 validator started accepting the official CRM tokens `{{nome_vendedor}}` and `{{empresa_vendedor}}`. v1 was evaluated with that code. The pipeline, validators and answer key did not change between v1 and v2. The only later code change was the fallback-template fix described in [chaos testing](robustness-chaos-testing.md). The fallback never triggered in the real runs, so no v1 or v2 result changed.

## References

- Prompting Guide, "Elements of a Prompt".
- Wei et al. (2022). *Chain-of-Thought Prompting Elicits Reasoning in Large Language Models*. arXiv:2201.11903.
- Yao et al. (2022). *ReAct: Synergizing Reasoning and Acting in Language Models*. arXiv:2210.03629.
- OpenAI, Structured Outputs guide.
