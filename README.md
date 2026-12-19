# IB9SR0 Individual Assignment — Student 5791377

Reusable bronze / silver / gold pipeline for the fictional community-library
dataset (calendar year 2025, layout variant D: `loans` carries the branch
**name** in column `branch` rather than `branch_id`).

## Run

```bash
# 1. (Re)generate the raw dataset from the student ID
PYTHONPATH=src python scripts/regenerate_raw.py

# 2. Run bronze -> silver -> gold, with checks at each layer
PYTHONPATH=src python run_pipeline.py

# 3. Run the automated unit tests
PYTHONPATH=src python -m pytest
```

Dependencies: pandas >= 2.2, pytest >= 8 (see `requirements.txt`).

## Layout

| Path | Purpose |
|---|---|
| `config/settings.py` | All settings: student ID, paths, reference labels, fine cap, loan periods. Logic never hard-codes these. |
| `scripts/generate_library_data_by_id.py` | The module's own dataset generator, copied **unmodified** from the module Colab notebook `library_data_generator.ipynb` (MJMortensonWarwick/AnalyticsEngineering2026). It is reused with attribution; all pipeline code in `src/` is written for this assignment. |
| `scripts/regenerate_raw.py` | Calls the generator with the student ID and writes `data/raw/`. |
| `src/bronze.py` | Loads raw files untouched; writes a manifest with rows, columns, SHA-256 and load time; scans money columns for non-GBP markers. |
| `src/dedup.py` | Conflict-aware key resolver: exact copies removed, agreeing same-key rows collapse to a winner, disagreeing rows flagged `dedup_conflict` for review. |
| `src/silver*.py` | Clean, deduplicate and flag each table; pure functions per table. |
| `src/gold.py` | Business-ready tables feeding the Tableau dashboard. |
| `src/*_checks.py` | Layer checks and reconciliation. |
| `tests/` | pytest unit tests for parsing and silver cleaning. |
| `docs/submission_report.md` | Submission report source: seven sections, AI cover sheet, appendices A (test log) and B (prompt log). |
| `docs/prompt_log.md` | Full prompt log: working requests, checks, dispositions and rejected attempts. |
| `data/raw/` | Generated raw files (kept as evidence; regenerable from the ID). |
| `data/processed/` | Bronze, silver, gold outputs and `checks.json` (git-ignored). |

## Gold tables

| File | Grain | Measures |
|---|---|---|
| `loans_by_month_branch.csv` | month × branch | `loans` |
| `returns_late_by_branch.csv` | branch | `returns`, `late_returns`, `late_rate` |
| `returns_late_by_month.csv` | month | `returns`, `late_returns`, `late_rate` |
| `loans_by_category_type.csv` | category × item_type | `loans` |
| `fines_by_branch_category.csv` | branch × category | `loans`, `total_fine_gbp` |

## Key conventions

- **Late**: a valid return (`return_date` present and not before `loan_date`)
  whose `return_date` is after `due_date`. The late-rate denominator is valid
  returns only; orders still out, lost, or returned before loan are excluded.
- **Fines**: negative fines and fines above the £10.00 cap are excluded from
  the total; blank fines count as £0.
- **Orphans**: loans referencing an unknown member or item are retained and
  flagged (`member_known`, `item_known`); unknown items fall under
  `Unknown` in gold so totals still reconcile.
- **Deduplication**: same-key rows are compared on a normalised signature;
  agreeing rows collapse to one deterministic winner, disagreements are flagged
  `dedup_conflict` and kept for review rather than silently merged.
- **Currency**: all amounts are recorded in GBP; bare numbers without a symbol
  are treated as GBP, and any non-GBP symbol or code fails the bronze check.
  No FX conversion is applied in this single-currency source.
- Re-running the pipeline produces the same gold outputs (deterministic), and
  the raw files are never modified after generation.
