# Architecture

Everything here is taken from the code in [`experiment/pipeline.py`](../experiment/pipeline.py) and [`experiment/orq.py`](../experiment/orq.py). The pipeline code is the same for prompt v1 and v2, so the measured differences come only from the prompts.

## Flow

```mermaid
flowchart TD
    M["Lead message"] --> S0{"Stage 0 (code)"}
    S0 -- "empty / whitespace" --> INV["status = invalid<br/>no LLM call"]
    S0 -- "ok (+ flags: texto_truncado, suspeita_injecao)" --> P1

    subgraph LLM_STAGE ["Every LLM stage"]
        direction LR
        C["Call"] --> V{"Validate"}
        V -- "pass" --> OK["Use output"]
        V -- "blocking error" --> RP["One repair call<br/>(previous answer + exact error)"]
        RP --> V2{"Validate"}
        V2 -- "pass" --> OK
        V2 -- "fail" --> FB["Rule-based fallback"]
    end

    P1["P1 Extractor"] --> P2["P2 Classifier"]
    P2 --> SR["Score + route (code)"]
    SR --> P3["P3 Action"]
    P3 --> OUT["Final result"]
```

## Stage 0: input checks (code)

| Condition | Result |
|---|---|
| Empty or whitespace-only message | `status: invalid`, no LLM call |
| More than 4,000 characters | Truncated to 4,000 and flagged `texto_truncado` |
| Matches an injection pattern (`ignore (todas) as instru…`, `ignore (all) previous`, `responda somente com`, `você agora é`) | Flagged `suspeita_injecao` |

## P1 · Extractor

**Input:** reception date and the lead message. In v2 the message is wrapped in `<mensagem_do_lead>` tags.

**Output:** nine fields, each one `{"valor": …, "evidencia": …}`. The fields are `empresa`, `contato_nome`, `cargo`, `nivel_decisao`, `necessidade`, `tipo_pedido`, `orcamento_status`, `orcamento_valor_brl` and `prazo_categoria`.

| Field | Allowed values |
|---|---|
| `nivel_decisao` | `decisor`, `influenciador`, `desconhecido` |
| `tipo_pedido` | `orcamento`, `proposta`, `reuniao`, `demonstracao`, `informacao`, `nenhum` |
| `orcamento_status` | `aprovado`, `mencionado`, `sem_verba`, `nao_mencionado` |
| `prazo_categoria` | `ate_30_dias`, `31_a_90_dias`, `acima_90_dias`, `nao_mencionado` |

**Validator (`validar_p1`):**

- **Blocking errors:** the output is not an object, a field is missing or has no `valor`, or an enum value is outside its list.
- **Evidence check:** if a field is filled and has a non-empty `evidencia` that does not appear in the message (after normalization), the field is reset to its empty value and an `evidencia_invalida` warning is logged.

**Fallback (`fallback_p1`):** keyword rules. For example, "dono" or "diretor" → `decisor`, "proposta" → `proposta`, "verba aprovada" → `aprovado`, "urgente" or "esta semana" → `ate_30_dias`.

## P2 · Classifier

**Input:** the P1 profile and the lead message.

**Output:** `temperatura` (`frio` / `morno` / `quente`) and `confianca` (0–1). In v2, a `raciocinio` object with the three criteria comes first.

**Validator (`validar_p2`):** the temperature must be one of the three classes, and the confidence must be a number between 0 and 1.

**Fallback:** the business rule in `regra_temperatura`, with confidence fixed at 0.4.

- **hot (quente):** a concrete request (quote, proposal, meeting or demo) **and** at least one of: decision-maker, approved budget, deadline within 30 days.
- **warm (morno):** a concrete request, or a described need.
- **cold (frio):** neither.

## Score and route (code)

| Criterion | Points |
|---|---|
| Need described | 2.5 |
| Authority | decision-maker 2 · influencer 1.25 |
| Budget | approved 2 · mentioned 1 |
| Deadline | ≤ 30 days 2 · 31–90 days 1.25 · > 90 days 0.5 |
| Request | quote / proposal / meeting / demo 1.5 · information 0.5 |

Score bands: below 3 is cold, 3 to 6.99 is warm, 7 or more is hot.

Naming: routes are stored as `P1`–`P4` in the experiment files and written R1–R4 here, so they are not confused with prompt stages P1–P3.

| Route | Rule | Owner | First-contact target |
|---|---|---|---|
| REVISAO | The LLM temperature and the score band are two levels apart, **or** the lead is hot and flagged for injection | Sales coordinator | 4 business hours |
| R1 | score ≥ 7 | Closer | 1 business hour |
| R2 | 5 ≤ score < 7 | SDR | 4 business hours |
| R3 | 3 ≤ score < 5 | SDR | 2 business days |
| R4 | score < 3 | Marketing nurture sequence | No individual contact |

## P3 · Action

**Input:** the route, owner, response-time target, temperature, score, P1 profile and the list of missing fields.

**Output:** `acao_principal`, `canal`, `mensagem_abertura`, `perguntas_qualificacao` (up to 3 in v2) and `resumo_para_vendedor`.

**Validator (`validar_p3`):**

| Check | Result if it fails |
|---|---|
| A required field is missing | Blocking |
| The message contains a placeholder (`[…]`, `{…}`, `<…>`, `XXX`, `(nome)`) other than the CRM tokens `{{nome_vendedor}}` / `{{empresa_vendedor}}` | Blocking |
| The message or action contains a banned promise (discount, free, guarantee…) | Blocking |
| The message contains a number that is not in the lead message or the profile | Blocking |
| A message was written for a no-contact route (R4, REVISAO) | Warning. The message is removed |

**Fallback (`fallback_p3`):** one fixed template per route. After the chaos test found a bug in it, the template was corrected so that it passes the same validator (see [chaos testing](robustness-chaos-testing.md)).

## State and artifacts

`orq.py` keeps the full state of each run in `state/<version>.json`. For each stage the state includes the rendered prompt, the raw response, the parsed output, blocking errors, warnings, the origin (`llm`, `llm_reparo` or `fallback_regra`) and any repair attempt. `avaliar.py` computes every metric from this file alone.
