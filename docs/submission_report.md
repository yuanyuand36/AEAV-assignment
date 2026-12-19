# IB9SR0 Analytics Engineering, AI & Visualisation — Individual Assignment 2026-2027

**University of Warwick · MSB AAI**
**Student number:** 5791377
**Submission file:** `5791377.pdf`
**Dataset:** fictional community-library service, calendar year 2025; student-ID seed 5791377, layout variant D (the `loans` table carries the branch **name** in column `branch`, not a branch id).

---

## Assignment cover sheet — use of Artificial Intelligence

*(This declaration is not counted towards the 3,000-word body limit.)*

**WHY I used a generative AI.** The module states that AI is expected in this
assignment, provided its use is controlled, independently checked and honestly
declared. I used the assistant to speed up routine scaffolding — draft pandas
cleaning and aggregation code, reusable check masks, and test cases — so that I
could spend the effort on reconciling outputs, stating definitions clearly, and
checking that each result traces back to the underlying data.

**WHAT I used it for.** Drafting layer structure and function skeletons;
drafting date/money parsers and cleaning functions; suggesting reconciliation
checks; and a rejected attempt to generate an offline Tableau workbook file.
Every drafted piece of code was read, modified where needed, re-run against my
own data, and reconciled before it was kept.

**WHICH AI was used.** Doubao, a generative AI assistant available in the
Doubao Work desktop client. The assistant's underlying model version was not
self-identified; no other AI coding or analytics tool was used.

**If any generated content was used directly in this submission, and where.**
No paragraph of the report prose was copied verbatim from the assistant; the
written narrative is my own. AI-assisted code lives in the files listed in
Section 5; it was not accepted as written but was executed, inspected and
corrected against the reconciled CSVs and the pytest suite. A generated
offline `.twb` that failed to open is documented in Appendix B as a rejected
attempt and was not used in the deliverable.

**Ownership.** I confirm that the work in this submission is my own and that I
hold intellectual ownership of it. I am able to explain the decisions, checks
and code on which it rests. The module's own dataset generator is reused with
explicit attribution (Section 5); all other pipeline code was written for this
assignment.

---

# Body

## 1. Pipeline in brief

I built a reusable bronze / silver / gold pipeline for the community-library
dataset generated from my student ID 5791377. The pipeline is designed to be
re-run on next month's data rather than working once on today's files: it runs
from start to finish through one orchestration entry point, keeps all settings
separate from the pipeline logic, and produces the same gold outputs on a
clean re-run.

**How it runs.** The entry point `run_pipeline.py` (`main`) runs three stages
in order, with a check after each, and writes the machine-readable results to
`data/processed/checks.json`:

1. **Bronze** (`src/bronze.py`) loads the four raw files untouched and records
   a manifest: source file, row count, columns, SHA-256 hash and UTC load
   time. The raw copy in `data/raw/` is never modified.
2. **Silver** (`src/silver.py` and `src/silver_*.py`) cleans, deduplicates and
   flags each table. Branches, members, items and loans are processed by
   separate functions so that one table's cleaning does not depend on another
   in an opaque way.
3. **Gold** (`src/gold.py`) aggregates the cleaned loans and reference tables
   into five business-ready CSVs that feed the Tableau dashboard.

**Generated-data row counts.** The dataset seeded by ID 5791377 produced:

| Table | Raw rows (generated) | Silver rows (cleaned) |
|---|---:|---:|
| branches | 8 | 8 |
| members | 832 | 800 |
| items | 1,200 | 1,200 |
| loans | 6,060 | 6,000 |

**Settings and re-runs.** All paths, the student ID, reference label maps, the
fine cap (£10.00) and gold filenames live in `config/settings.py`; the `src/`
code never hard-codes these. A second clean rebuild from an empty
`data/processed/` produced gold CSVs with identical hashes, so the pipeline
is deterministic and safe to re-run.

**Tool choice.** I used Python with pandas and pytest. The module covers
pandas, SQLite, DuckDB, dbt, Python and SQL; pandas was sufficient for these
flat CSV files and let me express cleaning and aggregation in small, testable
functions, while pytest gives reusable check primitives. I deliberately did not
use dbt: the brief notes dbt adds setup, version and adapter problems and
carries a higher debug risk, and a clean build in pandas scores on design and
checks rather than on the tool name.

## 2. Key decisions

The dataset arrived with real messiness; the decisions below state the problem
found in my own data, what I did, and why.

**Variant D layout — branch name, not id.** The `loans` table records the
branch in column `branch` as a name, not an id. `resolve_branch`
(`src/silver_loans.py`) strips and upper-cases the name and maps it to a
`branch_id` using the branches table; the resolved `branch_name` is carried
forward for reporting. Keeping the name in silver and resolving the id keeps
the join explicit and auditable.

**Three date formats.** Dates appear as ISO `YYYY-MM-DD`, `dd/mm/YYYY` and
`dd Mon YYYY`. `parse_date` (`src/parsing.py`) tries these formats in turn and
parses day-first, so an ambiguous day/month string is not read month-first;
unparsed values become NaT rather than being silently coerced.

**Members.** The members file contained exact duplicate rows and rows that
shared a `member_id`. `clean_members` (`src/silver_members.py`) first removes
exact copies, then compares remaining same-ID rows on a normalised signature
(parsed date, canonical band/membership, postcode). Rows that agree are the
same record and collapse to one deterministic winner; rows that disagree on a
substantive field are flagged `dedup_conflict` and retained for review rather
than merged by row order. Postcodes are stripped and upper-cased; age bands and
membership types map to the canonical labels in `config/settings.py`. 32
missing postcodes were retained rather than imputed — I had no reliable basis
to fill them, and dropping them would lose members.

**Items.** Category spellings vary (e.g. `non fiction`, `childrens`,
`ref.`); `normalise_category` (`src/silver_items.py`) maps these to five
canonical labels, with anything unrecognisable falling back to `Unknown`.
`item_type` is stripped but not title-cased (DVD is kept as DVD). 24 missing
replacement costs are retained; the cost field is left null for those rows
rather than guessed.

**Loans: duplicates and referential orphans.** `clean_loans`
(`src/silver_loans.py`) drops exact duplicate rows and then keeps one row per
`loan_id` (6060 → 6,000). Loans referencing an unknown member or item are
**retained and flagged** (`member_known`, `item_known`) rather than dropped;
orphan items are grouped under `Unknown` in gold so that totals still reconcile
to the 6,000 loans.

**Fines.** Negative fines and fines above the £10.00 cap are excluded from fine
totals; blank fines count as £0. These abnormal amounts are flagged
(`fine_is_negative`, `fine_above_cap`) rather than deleted, so the decision
can be audited.

**Late-return definition.** A return is late only if it is a *valid* return
(`return_date` present and not before the loan date) whose `return_date` is
after `due_date`. The late-rate denominator is valid returns only; orders
still out or lost (273 missing return dates) and returns before the loan date
(12 rows) are excluded from the rate. A `loan_before_join` flag marks loans
placed before the member joined (134 rows); these are flagged as a timing
anomaly but left in the loan table, because removing them would change the
loan count.

**Why these choices matter.** Every retained-but-flagged row keeps the totals
reconcilable while making the data-quality problem visible; the alternative —
dropping suspicious rows — would have made the dashboard look cleaner but
would have broken the reconciliation to 6,000 loans.

## 3. How I checked

Checks are layered the same way as the data: bronze baseline checks, silver
mask checks, gold reconciliation, and an automated test suite. Each check
records what was tested, the action (`fail` / `quarantine` / `flag`), the
number of bad rows, and what it showed.

**Bronze.** `check_bronze` compares each table's row count against the recorded
baseline (8 / 832 / 1,200 / 6,060); all passed. I also verified that raw and
bronze CSV bytes match, and that the manifest records a SHA-256 per source file.
The money columns are checked for non-GBP markers: the source records a single
currency, GBP, so bare numbers are treated as GBP and no FX conversion is
applied; another symbol or code would fail the check rather than parse silently.

**Silver.** Reusable primitives in `src/checks.py` build masks for unique keys,
non-null values, accepted categories and foreign-key matches;
`check_silver` packages them into records. Key checks and what they showed:

| Check | Bad rows | Response |
|---|---:|---|
| member_id unique | 0 | 24 exact copies removed; 8 same-record pairs collapsed to one per member. |
| member key conflict after normalisation | 0 | Same-ID rows agreeing after normalisation collapse; disagreeing rows are flagged and retained for review. |
| member postcode present | 32 | Missing postcodes retained, not imputed. |
| item key conflict after normalisation | 0 | Same-item-ID rows compared on the normalised signature; 0 conflicts. |
| item replacement_cost present | 24 | Missing costs retained; £ stripped where present. |
| loan_id unique | 0 | 60 exact duplicate rows removed; one row per loan. |
| loan key conflict after normalisation | 0 | Same-loan-ID rows compared on the normalised signature; 0 conflicts. |
| loan member known | 60 | Orphans retained and flagged `member_known=False`. |
| loan item known | 30 | Orphans retained and flagged `item_known=False`. |
| fine negative | 6 | Excluded from fine totals. |
| fine above cap (£10.00) | 3 | Excluded from fine totals. |
| return before loan | 12 | Excluded from the late-rate denominator. |
| return_date missing | 273 | Still out/lost; excluded from the late rate. |

**Gold reconciliation.** `check_gold` (`src/gold_checks.py`) reconciles each
gold table back to silver:

- G1 month×branch loans total 6,000 = silver loans 6,000.
- G3 category×type loans total 6,000 = silver loans 6,000.
- G2 branch returns 5,715 and late 897 match valid returns; G2 month returns
  5,715 and late 897 match again.
- Late rates lie in [0,1]: branch 12.72%–18.43%, month 14.01%–19.42%.
- G4 loans 5,991 = 6,000 − 9 abnormal fines; total fines £1,451.60, non-negative.

**Automated tests.** `pytest` runs 24 tests covering date/money parsing,
non-GBP marker detection, postcode normalisation, age-band and category
mapping, cost parsing, two-stage deduplication (same-record collapse and
conflict retention), branch resolution, orphan flags, late/valid-return logic
and fine flags. Final run: **24 passed**. Two failures were fixed as they arose:
initial tests compared NumPy booleans with `is True`/`is False`, which does
not hold; assertions were rewritten to `bool(...)` comparisons. Writing the
pytest cache on the iCloud-synced Desktop hit a file-provider lock, so the
cache provider was disabled in `pytest.ini` (`-p no:cacheprovider`).

**What a check could have caught.** Dropping orphans would have moved the
loan total below 6,000; summing negative fines would have inflated the fine
total; and a mis-parsed month-first date would have corrupted the late flag.
The reconciliation checks are designed to surface exactly these failures.

**Determinism.** Two clean rebuilds produced identical gold CSV hashes, and
the raw files were never modified after generation.

## 4. Dashboard and results

> *Screenshot placeholder: the assembled Tableau dashboard and the quoted
> sheets are exported to `docs/screenshots/` before the PDF is finalised.
> Each figure below is traced to a named gold table and column; the on-screen
> arrangement is confirmed when the dashboard is completed in Tableau Desktop.*

The dashboard answers four business questions, one view per question, using the
gold CSVs exported from the pipeline. No tables are joined inside Tableau; each
view has its own gold table.

**Q1 — Loan volume by month and branch.**
Source: `loans_by_month_branch.csv`; columns `month`, `branch_name`, `loans`.
Total loans are 6,000 (`loans`). July (701) and August (656) are the peaks;
December (395) is a partial month and is not directly comparable with full
months.

**Q2 — Late returns by branch and month.**
Sources: `returns_late_by_branch.csv`, `returns_late_by_month.csv`; columns
`returns`, `late_returns`, `late_rate`. Across 5,715 valid returns, 897 are
late, an overall late rate of **15.70%**. Branch rates range 12.72%
(Elmstead) to 18.43% (Brookfield); month rates range 14.01% to 19.42%. The rate
measures lateness against the library's own `due_date`, not customer
expectation, and its denominator is valid returns only.

**Q3 — Composition by category and item type.**
Source: `loans_by_category_type.csv`; columns `category`, `item_type`, `loans`.
Fiction 1,905 and Non-fiction 1,634 lead; Children 1,049, Film 933, Reference
449, and Unknown 30 (loans whose item could not be matched).

**Q4 — Fines by branch and category.**
Source: `fines_by_branch_category.csv`; columns `branch_name`, `category`,
`loans`, `total_fine_gbp`. Fines total **£1,451.60** over 5,991 loans. By
category: Film £679.00, Fiction £344.60, Non-fiction £320.20, Reference
£100.80, Unknown £7.00, and Children £0.00 (no fines). Negative and above-cap
fines were excluded. These are charged fines, not cash actually collected.

**Traceability.**

| Figure | Gold table · column |
|---|---|
| 6,000 total loans | `loans_by_month_branch.csv` · `loans` |
| Fiction 1,905 / Non-fiction 1,634 / Unknown 30 | `loans_by_category_type.csv` · `loans` |
| 5,715 returns, 897 late, 15.70% | `returns_late_by_branch.csv` · `returns`, `late_returns`, `late_rate` |
| £1,451.60 total; Film £679.00; Children £0 | `fines_by_branch_category.csv` · `total_fine_gbp` |

**Stated limitations.** The first and last months are partial, so monthly
trends are directional. The late rate is against the library's own estimated
due date. Fines are charged amounts, not cash received; vouchers and rounding
are not modelled here. Loans with unknown items sit under `Unknown` so totals
still reconcile.

## 5. Links to your code

The pipeline is organised so that each file has one responsibility. The code
is held in a Git repository on GitHub:
`https://github.com/yuanyuand36/AEAV-assignment`, branch `main`; the first
commit is `4d8c21f8030a6ddf195291c668f2e50cd7baf015`. The table below maps
each file to its responsibility and the reason for the design choice.

| File | Key functions | What it does and why it is written that way |
|---|---|---|
| `config/settings.py` | — | Student ID, paths, category/age-band maps, fine cap, loan periods, gold filenames. Settings are isolated so the pipeline can be re-run on new data without editing logic. |
| `scripts/generate_library_data_by_id.py` | — | The module's own dataset generator, copied **unmodified** from the module Colab notebook (MJMortensonWarwick/AnalyticsEngineering2026) and reused with attribution. |
| `scripts/regenerate_raw.py` | — | Calls the generator with the student ID and writes `data/raw/`; separates data generation from the pipeline. |
| `src/bronze.py` | `load_raw`, `build_bronze`, `check_bronze`, `_sha256` | Loads raw files as strings without coercion, writes a manifest with rows, columns, SHA-256 and load time, and checks baseline row counts. |
| `src/parsing.py` | `parse_date`, `parse_date_series`, `parse_money`, `clean_label`, `detect_non_gbp_marker` | Shared day-first date parser, GBP money parser, label normaliser and non-GBP marker detector, reused by every silver table to keep parsing consistent. |
| `src/checks.py` | `mask_unique`, `mask_not_null`, `mask_accepted`, `mask_fk`, `record` | Reusable check masks and a record packager; layer code combines them into auditable check results. |
| `src/dedup.py` | `resolve_key_duplicates` | Conflict-aware key resolver: exact copies removed; same-key rows compared on a normalised signature, agreeing rows collapse to a deterministic winner, disagreeing rows are flagged `dedup_conflict` and retained for review. |
| `src/silver.py` | `_read`, `build_silver` | Orchestrates the four silver cleaners and writes silver CSVs; keeps the per-table cleaners decoupled. |
| `src/silver_members.py` | `normalise_postcode`, `clean_members` | Member postcode/band/membership normalisation and one-row-per-member deduplication. |
| `src/silver_items.py` | `normalise_category`, `clean_items` | Category normalisation to five labels, type stripping, cost parsing, `Unknown` fallback. |
| `src/silver_loans.py` | `resolve_branch`, `clean_loans` | Loan deduplication, branch resolution, orphan and validity flags, late-return and fine flags. |
| `src/silver_branches.py` | `clean_branches` | Branch reference-table cleaning. |
| `src/gold.py` | `_enrich`, `build_gold` | Enriches loans with item category/type and month, then builds the five gold tables G1–G4. |
| `src/silver_checks.py`, `src/gold_checks.py` | `check_silver`, `check_gold` | Layer-level checks and reconciliation back to silver counts and ranges. |
| `run_pipeline.py` | `main` | End-to-end orchestration: bronze → silver → gold, checks after each, writes `checks.json`, exits non-zero on a failed reconciliation. |
| `tests/` | `test_parsing`, `test_silver_members`, `test_silver_items`, `test_silver_loans` | pytest unit tests for parsing and silver cleaning; kept beside the code they cover. |
| `docs/` | — | `test_log.md` (Appendix A), `prompt_log.md` (Appendix B), `dashboard_spec.md`, `tableau_build_guide.md`. |

A bare repository link would not show what each piece does; the table above
maps each file to its responsibility and the reason for the design choice.

## 6. Your use of AI

**How prompts were scoped.** I used the Doubao generative assistant as a
drafting and scaffolding partner, not as an authority, and I designed the
working prompts around the feedback that loose, broad prompts are hard to
verify. Each request was scoped to one layer, one table or one rule (for
example, "clean the members table" or "parse the three date formats"), rather
than one open-ended instruction such as "clean all the tables" or "build the
gold table". Every request records its source in Appendix B — whether it came
from the brief, from a problem found in my own data, or from an assistant
suggestion — and each output was expected to be checkable against a specific
reconciliation number rather than accepted on appearance. I kept the decisions
in my own judgement: the assistant drafted code and wording; I chose the
definitions, the grain and the cleaning rules, and I narrated the checks in
this report instead of relying on the assistant's summary.

**What I checked, independently.** After each draft I re-ran the pipeline,
reconciled the gold totals back to silver counts (6,000 loans; 5,715 valid
returns; 897 late; £1,451.60 fines), and ran the 24-test pytest suite. A summary
the assistant wrote about its own code was treated only as a draft review; an
AI reviewing its own output is not an independent check. The independent checks
were the re-run, the reconciliation against silver counts and the test suite,
all recorded in Appendix A and Appendix B.

**What I rejected or corrected.** I did not grant open-ended agency to produce
the whole pipeline or the whole gold layer in one pass; each gold table was
built and reconciled separately. An offline `.twb` the assistant generated
failed to open in Tableau (error `2805CF18`, worksheets had no visual
representation); it was documented as a rejected attempt and not used. The
NumPy boolean assertion bug was fixed after the test run exposed it, and the
pytest-cache deadlock was resolved by disabling the cache provider. I did not
add techniques from other workshops that did not apply to this library
dataset; the pipeline stays focused on the five gold tables.

**What I could not verify.** The final Tableau dashboard layout is assembled
by hand in Tableau Desktop; quoted figures trace to the gold CSVs, but the
on-screen arrangement is confirmed when the dashboard is exported. The
generator script is the module's own code and is attributed.

## 7. Reflection

If this pipeline had to run for a year, the first change would be to make the
month parameter and input paths fully parameterised rather than fixed to the
2025 calendar year, and to support incremental or periodic loads that append
a month's loans without reprocessing history. I would add schema-level tests
(expected columns, types, key uniqueness) that run before the silver stage,
and a small data-quality summary that surfaces flag counts each run, so a
new month's outliers are visible without opening the CSVs.

What went wrong during this work was mostly environmental and workflow-related.
Files on the iCloud-synced Desktop periodically hit a file-provider lock
(`Resource deadlock avoided`), which disrupted the pytest cache and file
reads; the offline Tableau workbook attempt failed to load; and GUI automation
in Tableau proved unreliable for switching sheets and dragging fields. In
retrospect I would have kept the working copy in a non-synced folder from the
start, initialised Git and committed earlier, and confirmed the Tableau build
path before polishing pipeline code. The main lesson is that speed-up from AI
is only valuable when every draft is re-run, reconciled and traceable; the
checks, not the dashboard appearance, are what make the work defensible.

---

# Appendix A — Test log

*(Full test log reproduced from `docs/test_log.md`; see that file for the
machine-readable `data/processed/checks.json`.)*

## Environment

- macOS (Apple silicon), Python 3.9.6, pandas 2.2.3, pytest 8.4.2.
- Raw dataset generated from student ID **5791377** (variant D: loans carries
  the branch name in column `branch`).
- Machine-readable results are written to `data/processed/checks.json` by
  `run_pipeline.py`; this log summarises what was checked, what it showed,
  and what was changed.

## A.1 Bronze — raw baseline

| Table | Rows (saw) | Expected | Result |
|---|---:|---:|---|
| branches | 8 | 8 | pass |
| members | 832 | 832 | pass |
| items | 1,200 | 1,200 | pass |
| loans | 6,060 | 6,060 | pass |

Bronze keeps the raw files byte-for-byte (verified: raw CSV bytes equal bronze
CSV bytes). The manifest records source file, row count, columns, SHA-256 and
UTC load time. The money columns carry only `£` or a bare number (GBP); a
non-GBP symbol or code would be flagged as a failed check. No FX conversion is
applied in this single-currency source.

## A.2 Silver — cleaning and flags

After cleaning and deduplication: branches 8, members 800, items 1,200,
loans 6,000.

| Check | Action | Bad rows | What it showed / response |
|---|---|---:|---|
| member_id unique | fail | 0 | 24 exact copies removed; 8 same-record pairs collapsed to one per member. |
| member join_date parsed | fail | 0 | All three date formats parsed; no unparsed dates. |
| member age_band accepted | fail | 0 | All spellings mapped to the five canonical bands. |
| member membership accepted | fail | 0 | Standard / Junior / Concession only. |
| member postcode present | flag | 32 | Missing postcodes retained (not imputed). |
| member home_branch known | flag | 0 | All member branches resolve. |
| member key conflict after normalisation | fail | 0 | Same-ID rows agreeing after normalisation collapse; disagreeing rows flagged and retained for review. |
| item_id unique | fail | 0 | No duplicate item IDs. |
| item_type accepted | fail | 0 | Book / DVD / Audiobook; DVD is not title-cased. |
| item replacement_cost present | flag | 24 | Missing costs retained; £ stripped where present. |
| item category recognised | flag | 0 | Unknown spellings fall back to `Unknown`; none left unrecognised here. |
| item key conflict after normalisation | fail | 0 | Same-item-ID rows compared on the normalised signature; 0 conflicts. |
| loan_id unique | fail | 0 | 60 exact duplicate rows removed; one row per loan. |
| loan branch resolved | fail | 0 | All loan branch names resolve to a branch_id after strip/upper. |
| loan key conflict after normalisation | fail | 0 | Same-loan-ID rows compared on the normalised signature; 0 conflicts. |
| loan member known | quarantine | 60 | Orphan members retained and flagged `member_known=False`. |
| loan item known | quarantine | 30 | Orphan items retained and flagged `item_known=False`. |
| fine negative | flag | 6 | Excluded from fine totals. |
| fine above cap (£10.00) | flag | 3 | Excluded from fine totals. |
| return before loan | flag | 12 | Excluded from the late-rate denominator. |
| loan before join | flag | 134 | Flagged as a timing anomaly; left in the loan table. |
| return_date missing | flag | 273 | Still out or lost; excluded from late rate. |

### Silver distributions (reconciled truth)

- Age band: Under 12 125, 12-17 96, 18-34 193, 35-59 216, 60+ 170.
- Membership: Standard 475, Junior 221, Concession 104.
- Item category: Fiction 399, Non-fiction 336, Children 290, Film 122,
  Reference 53.
- Item type: Book 895, DVD 186, Audiobook 119.

## A.3 Gold — reconciliation

| Check | Result | Note |
|---|---|---|
| G1 loans reconcile to silver loans | pass | G1 total 6,000 = silver 6,000 |
| G3 loans reconcile to silver loans | pass | G3 total 6,000 = silver 6,000 |
| G2 branch returns reconcile | pass | returns 5,715 = valid returns 5,715 |
| G2 branch late reconcile | pass | late 897 = late 897 |
| G2 branch late rate in [0,1] | pass | min 12.72%, max 18.43% |
| G2 month returns / late reconcile | pass | 5,715 / 897 |
| G2 month late rate in [0,1] | pass | min 14.01%, max 19.42% |
| G4 loans after excluding abnormal fines | pass | 5,991 = 6,000 − 9 abnormal |
| G4 fine total non-negative | pass | total £1,451.60 |

Headline figures: overall late rate 897 / 5,715 = 15.70%. G4 excludes 6
negative fines and 3 above-cap fines; blank fines count as £0.

## A.4 Automated tests

`pytest` — 24 passed. Covers date/money parsing, non-GBP marker detection,
postcode normalisation, age-band and category mapping, cost parsing, two-stage
deduplication (same-record collapse and conflict retention), branch resolution,
orphan flags, late/valid-return logic, fine flags and the loan-before-join flag.

## A.5 Determinism and raw preservation

- Two clean rebuilds from empty `data/processed/` produced identical gold CSV
  hashes (deterministic re-run).
- Raw files were never modified: raw and bronze CSV bytes match for all four
  tables.

## A.6 Issues encountered and fixed

1. **pytest bool identity**: initial tests compared `np.bool_` scalars with
   `is True`/`is False`, which fails on NumPy booleans. Rewrote assertions to
   `bool(...)` comparisons.
2. **pytest cache deadlock**: writing `.pytest_cache/` on the iCloud-synced
   Desktop hit a file-provider lock. Disabled the cache provider in
   `pytest.ini` (`-p no:cacheprovider`).
3. **Date parsing**: dates arrive in ISO, `dd/mm/YYYY` and `dd Mon YYYY`; the
   parser is day-first so ambiguous strings are not read month-first.

# Appendix B — Prompt log

This log records the working requests made during the assignment, the source
and purpose of each, what the generative assistant produced, the independent
check I ran, and the disposition (kept / modified / rejected). It is the audit
trail behind Section 6 of the submission. Verbatim chat messages are not
retained; the prompts below are recorded as the task requested at each stage,
and the runnable result of every stage is in the repository under `src/`,
`scripts/`, `tests/` and `config/`.

**Discipline note.** Following the module guidance and the in-class-test
feedback, prompts were kept narrow and specific (one layer / one table / one
rule at a time) rather than broad instructions such as "clean all the tables".
Outputs were treated as drafts to be re-run and reconciled, not as finished
answers. An AI reviewing its own output was **not** treated as an independent
check.

| # | Working request (prompt / intent) | Source / reason | Assistant output | My independent check | Disposition |
|---|---|---|---|---|---|
| 1 | Reproduce the dataset from student ID 5791377 and confirm variant D layout (loans carries branch name in column `branch`). | Brief: each student's data is seeded by their ID; row counts must match the generated files. | Copied the module's own generator (`scripts/generate_library_data_by_id.py`, unmodified, attributed) and a wrapper `regenerate_raw.py` that writes `data/raw/`. | Read `data/raw/` headers and baselines: branches 8, members 832, items 1200, loans 6060; dictionary matches variant D. | Kept. Generator reused with attribution; wrapper written for this assignment. |
| 2 | Propose a bronze / silver / gold design with settings kept separate from logic. | Brief: three layers, re-runnable, settings (paths, IDs, reference labels, caps) separated from logic. | Layer map and a `config/settings.py` holding student ID, paths, category/age-band maps, fine cap and gold filenames; orchestration `src/silver.py` and entry point `run_pipeline.py`; reference-table cleaner `src/silver_branches.py`. | Checked that no `src/` file hard-codes a path, ID or reference list; all come from `config/settings.py`. | Kept, after verifying the separation rule held in every module. |
| 3 | Build bronze: load raw files untouched, record row counts, columns, SHA-256 and load time. | Brief: bronze keeps raw data with load information; raw must never be modified. | `src/bronze.py` (`load_raw`, `build_bronze`, `check_bronze`, `_sha256`). | Compared raw and bronze CSV bytes (byte-for-byte match); manifest row counts match the recorded baseline. | Kept. |
| 4 | Write shared parsing for three date formats, £-money, and whitespace labels. | Data: dates arrive ISO, `dd/mm/YYYY`, `dd Mon YYYY`; fines carry a £; labels have stray spaces. | `src/parsing.py`: `parse_date`, `parse_date_series`, `parse_money`, `clean_label`, `detect_non_gbp_marker`. Day-first parsing to avoid month/day swaps. | Unit tests parse each format; unparsed dates return NaT; money blank -> NaN; non-GBP symbols/codes are flagged. | Kept. |
| 5 | Clean members: normalise postcode, age band and membership; deduplicate to one row per member. | Problems in own data: duplicate rows, repeated member IDs, mixed spellings of bands/membership, missing postcodes. | `src/silver_members.py`: `normalise_postcode`, `clean_members`; two-stage resolver `src/dedup.py`. | Members 832 -> 800; 24 exact copies removed; 8 same-record pairs collapsed; 32 missing postcodes retained. Same-ID rows agreeing after normalisation collapse; disagreeing rows are flagged `dedup_conflict` and retained for review. | Kept. Missing postcodes flagged, not filled; conflicts are not silently merged. |
| 6 | Clean items: normalise category to five labels, keep item_type as-is, parse cost, fall back to `Unknown`. | Problems: category spelling variants; 24 missing replacement costs; unrecognisable categories. | `src/silver_items.py`: `normalise_category`, `clean_items`. | Category map against `config/settings.py`; item count 1200 unchanged; 24 missing costs retained; unrecognised -> `Unknown`. | Kept. |
| 7 | Clean loans: drop exact duplicates then resolve one row per loan_id; resolve branch name to id; flag orphan members/items; compute validity and lateness flags. | Problems: 60 duplicate loan rows; branch name rather than id; 60 orphan members, 30 orphan items; negative/above-cap fines; return-before-loan; missing return dates; loan-before-join timing anomaly. | `src/silver_loans.py`: `resolve_branch`, `clean_loans`; two-stage resolver `src/dedup.py`; flags `member_known`, `item_known`, `fine_is_negative`, `fine_above_cap`, `return_before_loan`, `valid_return`, `is_late`, `loan_before_join`. | Loans 6060 -> 6000; 60 exact copies removed; 0 residual loan_id conflicts; every branch name resolves; orphan rows retained and flagged; late defined only over valid returns (`return_date > due_date`). | Kept. Orphans retained, not dropped, so totals still reconcile. |
| 8 | Build the gold aggregations one table at a time: month×branch loans, branch/month late share, category×type loans, branch×category fines. | Brief: gold is business-ready and feeds Tableau; figures must reconcile to silver. | `src/gold.py`: `_enrich`, `build_gold` producing G1 month×branch, G2 branch/month late, G3 category×type, G4 fines, each aggregated from its own grain. | Reconciled: G1 loans 6,000; G3 loans 6,000; G2 returns 5,715 / late 897; G4 loans 5,991 after excluding 9 abnormal fines; fines £1,451.60. | Kept. Each table reconciled separately before being kept. |
| 9 | Add reusable check primitives and layer-level reconciliation. | Brief: checks at each layer that could reveal a problem; record what was checked, what it showed. | `src/checks.py` (`mask_unique`, `mask_not_null`, `mask_accepted`, `mask_fk`, `record`); `src/silver_checks.py` `check_silver`; `src/gold_checks.py` `check_gold`. | Every check in `data/processed/checks.json` passed; bad-row counts recorded in the test log. | Kept. |
| 10 | Add automated unit tests and fix failures as they appear. | Brief: automated or manual checks accepted; evidence of what was fixed as a result. | `tests/` covering parsing, non-GBP markers, postcode, band/category maps, cost, two-stage deduplication (same-record collapse and conflict retention), branch resolution, orphan flags, late/valid-return and fine flags. | First run failed on NumPy bool identity (`is True`/`is False`); rewrote assertions to `bool(...)` comparisons. `.pytest_cache/` deadlocked on the iCloud Desktop; disabled the cache provider in `pytest.ini`. | Modified; final run **24 passed**. |
| 11 | Verify safe re-run: two clean rebuilds give identical gold outputs. | Brief: safe re-runs so running twice gives the same result. | Determinism check: rebuild from empty `data/processed/` twice and compare gold CSV hashes. | Gold CSV hashes identical across the two rebuilds; raw files never modified. | Kept. |
| 12 | Connect the five gold CSVs in Tableau and build five views plus one dashboard. | Brief: export gold to CSV and build a Tableau dashboard answering the business questions. | Click-by-click guide `docs/tableau_build_guide.md`; workbook `Book1.twb` connected to the local gold files. | Verified preview row/field types in Tableau (e.g. fines 48 rows, 5 fields); remaining view assembly and dashboard layout are completed in Tableau Desktop by hand; screenshots saved to `docs/screenshots/`. | In progress at submission; views specified by source table and columns in Section 4. |
| 13 | (Rejected) Generate an offline `.twb` XML directly and open it in Tableau. | Attempted to automate view assembly when GUI automation was unreliable. | `tools/build_workbook.py` wrote a `.twb` with five datasources, five worksheets and one dashboard. | Tableau opened the file but raised error `2805CF18` (dashboard-referenced worksheets had no visual representation); the worksheet model did not load. The XML could not be verified as rendered. | **Rejected.** The unverifiable workbook was not used; code retained in `tools/` for reference only. The GUI hand-build in `Book1.twb` is the retained path. |
| 14 | Draft the seven-section submission with traceable figures and code links. | Brief: decisions, checks and results traceable back to named gold tables/columns and to files/functions. | Section drafts and this prompt/test log. | Every quoted figure traced to a named gold table and column (Section 4 table); every code reference mapped to a file/function in Section 5. | Kept, with wording and figures checked against the reconciled CSVs. |
| 15 | (Later review) Add fallback checks: conflict-aware key deduplication and an explicit single-currency assumption. | Review against the in-class feedback and my own data: an order-dependent `keep first` dedup and an unstated GBP default could not be verified against next month's data; the feedback flagged insufficient checking evidence. | `src/dedup.py` `resolve_key_duplicates`; `detect_non_gbp_marker` in `parsing.py`; bronze currency scan; three silver `dedup_conflict` checks; new pytest cases for same-record collapse, conflict retention and non-GBP markers. | Re-ran the audit: 8 member pairs agree after normalisation, 0 conflicts; 0 non-GBP markers; 24 tests passed; gold CSV hashes unchanged. | Kept. Conflicts are retained for review rather than silently merged; GBP is stated as an explicit assumption with a failing check on any other currency marker. |

## Suggestions rejected or corrected

- **Broad prompts avoided.** The in-class feedback flagged prompts like "AI,
  please clean all the tables" as too loose to verify. I kept each request to a
  single layer, table or rule so the output could be checked against a specific
  reconciliation number.
- **Unverified workbook rejected.** The offline `.twb` that failed to load was
  not passed off as working; it is documented here as a rejected attempt.
- **AI self-review not accepted as a check.** Where the assistant summarised its
  own code, that was treated as a draft review; the actual check was the
  re-run, reconciliation against silver counts, and the pytest suite.
- **Over-application of module techniques.** Techniques from other workshops were
  not added unless they applied to this library dataset; the pipeline stays
  focused on the five gold tables.

## What I could not verify at submission

- The final Tableau dashboard layout and screenshots are assembled in Tableau
  Desktop by hand; each quoted figure is traceable to the gold CSV, but the
  on-screen arrangement is confirmed when the dashboard is completed and
  exported.
- The generator script is the module's own code; any reuse is attributed in
  the README and Section 5.

# References

- Module dataset generator: `library_data_generator.ipynb`,
  MJMortensonWarwick/AnalyticsEngineering2026 (reused with attribution).
- IB9SR0 Individual Assignment Question and Guidance 2026-2027, University of
  Warwick.
