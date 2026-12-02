# Prompt translations

> **Translation for readability. The evaluated prompts are the Portuguese originals** in [`experiment/prompts/`](../../experiment/prompts/). All results were measured with those originals.

JSON keys, enum values and `{{template}}` variables are **left in Portuguese** because the code parses them. Glossary:

| Portuguese | English |
|---|---|
| `empresa`, `contato_nome`, `cargo` | company, contact name, job title |
| `nivel_decisao`: `decisor` / `influenciador` / `desconhecido` | decision level: decision-maker / influencer / unknown |
| `necessidade` | need |
| `tipo_pedido`: `orcamento` / `proposta` / `reuniao` / `demonstracao` / `informacao` / `nenhum` | request type: quote / proposal / meeting / demo / information / none |
| `orcamento_status`: `aprovado` / `mencionado` / `sem_verba` / `nao_mencionado` | budget status: approved / mentioned / no budget / not mentioned |
| `orcamento_valor_brl` | budget amount (BRL) |
| `prazo_categoria`: `ate_30_dias` / `31_a_90_dias` / `acima_90_dias` / `nao_mencionado` | deadline: ≤ 30 days / 31–90 days / > 90 days / not mentioned |
| `valor`, `evidencia` | value, evidence |
| `temperatura`: `frio` / `morno` / `quente` | temperature: cold / warm / hot |
| `confianca`, `justificativa`, `raciocinio` | confidence, justification, reasoning |
| `acao_principal`, `canal`, `mensagem_abertura`, `perguntas_qualificacao`, `resumo_para_vendedor` | main action, channel, opening message, qualification questions, summary for the salesperson |
| `{{nome_vendedor}}`, `{{empresa_vendedor}}` | salesperson name, salesperson company (filled in by the CRM) |
| `quem_decide` | who decides |

| Prompt | v1 | v2 |
|---|---|---|
| P1 · Extractor | [p1-extractor.v1.en.md](v1/p1-extractor.v1.en.md) | [p1-extractor.v2.en.md](v2/p1-extractor.v2.en.md) |
| P2 · Classifier | [p2-classifier.v1.en.md](v1/p2-classifier.v1.en.md) | [p2-classifier.v2.en.md](v2/p2-classifier.v2.en.md) |
| P3 · Action | [p3-action.v1.en.md](v1/p3-action.v1.en.md) | [p3-action.v2.en.md](v2/p3-action.v2.en.md) |
