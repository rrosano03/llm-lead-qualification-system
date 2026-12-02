# P2 · Classifier (v1): English translation

> Translation for readability. The evaluated prompt is the Portuguese original: [`experiment/prompts/v1/p2_classificador.txt`](../../../experiment/prompts/v1/p2_classificador.txt).

```text
### CONTEXT
You work for a company that sells AI customer-service automation to small and mid-sized businesses. The sales team prioritizes contacts by the lead's temperature: hot, warm or cold.

### INSTRUCTION
Classify the lead's temperature as "frio" (cold), "morno" (warm) or "quente" (hot), using the extracted profile and the original message.

### INPUT DATA
Extracted profile:
{{perfil}}

Original lead message:
{{mensagem}}

### OUTPUT FORMAT
Reply in JSON, in this format:
{"temperatura": "frio | morno | quente", "confianca": 0.0, "justificativa": "short explanation"}
```
