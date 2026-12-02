# Redactions and omissions

This folder is the code and data package submitted with the capstone. It differs from the submitted package only in the changes listed here.

## Redactions

In three v1 runs, the model signed the opening message with a company name that appears in no input to the pipeline. The original report calls this environment contamination (error pattern EP7). The name is a real company's, so every occurrence was replaced with the single word `REDACTED`.

| File | Occurrences | Replacement |
|---|---|---|
| `out/v1/p3/A3_r1.txt` | 1 | company name → `REDACTED` |
| `out/v1/p3/A3_r3.txt` | 1 | company name → `REDACTED` |
| `out/v1/p3/C3_r2.txt` | 1 | company name → `REDACTED` |
| `jobs/v1/p3/A3_r1_rep.txt` | 1 | company name → `REDACTED` (the repair prompt repeats the previous answer) |
| `jobs/v1/p3/A3_r3_rep.txt` | 1 | company name → `REDACTED` |
| `jobs/v1/p3/C3_r2_rep.txt` | 1 | company name → `REDACTED` |
| `state/v1.json` | 6 | company name → `REDACTED` (raw and parsed copies of the three answers) |

No other text was changed. The replacement is a single word with no brackets, braces or digits, so it cannot change any validator result: placeholder detection, the invented-number check and the word count all behave as before.

**Verification.** After the redaction, `avaliar.py` (v1, v2, v1_holdout, v2_holdout) and `caos.py` were re-run on a copy of this folder. All five regenerated files (`metricas_v1.json`, `metricas_v2.json`, `metricas_v1_holdout.json`, `metricas_v2_holdout.json`, `caos_resultado.json`) are identical to the files in the original package.

## Omitted from the submitted package

| File | Reason |
|---|---|
| `Relatorio_Sistema_de_Prompts.pdf` | Original report. Not published, available on request. Its content is documented in English in [`../docs/`](../docs/) |
| `README.md` (Portuguese) | Replaced by the English [`README.md`](README.md) in this folder, which gives the same structure and reproduction commands |

## Provenance

- Original package: submitted course ZIP, SHA-256 `8989f37f266846533c0d49f09a44b5b7b29760c9678a47376dc968d91fffca97`. Kept unmodified by the author.
- 582 files come from the submitted package: 280 in `jobs/`, 280 in `out/`, 4 in `state/`, 6 prompts, 2 answer keys, 4 Python scripts and 6 result JSON files. Apart from the 7 redacted files, all of them are byte-identical to the submitted package. `README.md` and `REDACTIONS.md` were added.
