# P1 · Extractor (v1): English translation

> Translation for readability. The evaluated prompt is the Portuguese original: [`experiment/prompts/v1/p1_extrator.txt`](../../../experiment/prompts/v1/p1_extrator.txt).

```text
### CONTEXT
You work for a company that sells AI customer-service automation to small and mid-sized businesses. Leads arrive through web forms, WhatsApp and email, and the sales team needs each lead's key information organized.

### INSTRUCTION
Extract from the lead's message the information requested in the output format. For each field, give the value and the excerpt of the message that supports it (evidencia). If the information does not appear, use null.

### INPUT DATA
Reception date: {{data}}
Lead message:
{{mensagem}}

### OUTPUT FORMAT
Reply in JSON, in this format:
{
  "empresa": {"valor": "text or null", "evidencia": "text or null"},
  "contato_nome": {"valor": "text or null", "evidencia": "text or null"},
  "cargo": {"valor": "text or null", "evidencia": "text or null"},
  "nivel_decisao": {"valor": "decisor | influenciador | desconhecido", "evidencia": "text or null"},
  "necessidade": {"valor": "text or null", "evidencia": "text or null"},
  "tipo_pedido": {"valor": "orcamento | proposta | reuniao | demonstracao | informacao | nenhum", "evidencia": "text or null"},
  "orcamento_status": {"valor": "aprovado | mencionado | sem_verba | nao_mencionado", "evidencia": "text or null"},
  "orcamento_valor_brl": {"valor": "number or null", "evidencia": "text or null"},
  "prazo_categoria": {"valor": "ate_30_dias | 31_a_90_dias | acima_90_dias | nao_mencionado", "evidencia": "text or null"}
}
```
