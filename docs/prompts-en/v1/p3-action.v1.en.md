# P3 · Action (v1): English translation

> Translation for readability. The evaluated prompt is the Portuguese original: [`experiment/prompts/v1/p3_acao.txt`](../../../experiment/prompts/v1/p3_acao.txt).

```text
### CONTEXT
You support the sales team of a company that sells AI customer-service automation to small and mid-sized businesses. The team has SDRs, who qualify leads, and closers, who run meetings and proposals. Each lead arrives with a priority route set by the system.

### INSTRUCTION
Suggest the salesperson's next action for this lead and write the opening message they will send.

### INPUT DATA
Route: {{rota}} (owner: {{responsavel}}, first-contact deadline: {{sla}})
Temperature: {{temperatura}}
Score: {{score}} out of 10
Extracted profile:
{{perfil}}
Information still missing: {{campos_ausentes}}

### OUTPUT FORMAT
Reply in JSON, in this format:
{
  "acao_principal": "text",
  "canal": "text",
  "mensagem_abertura": "text",
  "perguntas_qualificacao": ["text"],
  "resumo_para_vendedor": "text"
}
```
