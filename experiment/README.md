# Experiment package

The code, prompts, answer keys, raw model inputs and outputs, and computed metrics, as submitted with the capstone. The only changes are a few documented redactions ([REDACTIONS.md](REDACTIONS.md)). File names, code and data are in Portuguese, as submitted.

| Path | Contents |
|---|---|
| `pipeline.py` | Stage 0, validators, scoring, routing and fallbacks |
| `orq.py` | Orchestrator: renders prompts into `jobs/`, reads answers from `out/`, validates, creates repair prompts, applies fallbacks, keeps state |
| `avaliar.py` | Computes per-prompt and end-to-end metrics from `state/` |
| `caos.py` | Chaos test: defective outputs, double failures, degraded mode, extreme inputs |
| `prompts/v1/`, `prompts/v2/` | The three prompts in both versions (`p1_extrator`, `p2_classificador`, `p3_acao`). English translations are in [`../docs/prompts-en/`](../docs/prompts-en/) |
| `gabarito/casos.json` | 12 suite cases with answer keys, reference date and the answer-key revision log |
| `gabarito/holdout.json` | 6 holdout cases written after v2 |
| `jobs/<version>/<stage>/` | Every prompt as sent to the model, including the framing instruction. `*_rep.txt` files are repair prompts |
| `out/<version>/<stage>/` | Every response as received |
| `state/<version>.json` | Full pipeline state per run |
| `metricas_*.json` | Computed metrics: `resumo` (summary) and `linhas` (per run) |
| `caos_resultado.json` | Chaos test result after the fallback fix |
| `caos_resultado_antes_correcao.json` | Chaos test result that revealed the fallback bug |

`<version>` is `v1`, `v2`, `v1_holdout` or `v2_holdout`. The holdout runs use the v1 and v2 prompts.

## Reproduce the metrics (offline)

Python 3.9 or later, standard library only. The scripts open files without an explicit encoding, so they need a UTF-8 locale. On other systems, run them with `PYTHONUTF8=1`. Run from this folder:

```bash
python3 avaliar.py v1
python3 avaliar.py v2
CASOS_FILE=holdout.json python3 avaliar.py v1_holdout
CASOS_FILE=holdout.json python3 avaliar.py v2_holdout
python3 caos.py
```

These commands overwrite `metricas_*.json` and `caos_resultado.json` with byte-identical content. `git diff` shows no changes.

## Run a new prompt version (requires a model)

```bash
python3 orq.py jobs v3 p1      # render prompts into jobs/v3/p1/
# send each file to the model and save the answer to out/v3/p1/<same name>
python3 orq.py ingest v3 p1    # validate answers, create repair prompts (*_rep.txt)
python3 orq.py final v3 p1     # apply the repair or the fallback
# repeat for p2 and p3, then:
python3 avaliar.py v3
```

`orq.py` writes and reads files. The step "send each file to the model" happens outside the code. In the original experiment, isolated Claude Haiku instances in an agent environment did it. In production, it would be an API call. No v3 has been run.
