# Test log — Student 5791377

## Environment

- macOS (Apple silicon), Python 3.9.6, pandas 2.2.3, pytest 8.4.2.
- Raw dataset generated from student ID **5791377** (layout variant D: loans
  carries the branch name in column `branch`).
- Machine-readable results are written to `data/processed/checks.json` by
  `run_pipeline.py`; this log summarises what was checked, what it showed,
  and what was changed.

## 1. Bronze — raw baseline

| Table | Rows (saw) | Expected | Result |
|---|---:|---:|---|
| branches | 8 | 8 | pass |
| members | 832 | 832 | pass |
| items | 1200 | 1200 | pass |
| loans | 6060 | 6060 | pass |

Bronze keeps the raw files byte-for-byte (verified: raw CSV bytes equal bronze
CSV bytes). The manifest records source file, row count, columns, SHA-256 and
UTC load time.

A currency check scans the money columns (`items.replacement_cost`,
`loans.fine_charged`): only `£` or a bare number (GBP) appears, 0 non-GBP
markers. Source amounts are recorded in a single currency, GBP; a `$`, `€`,
`¥` or another 3-letter currency code would be flagged as a failed check.

## 2. Silver — cleaning and flags

After cleaning and deduplication: branches 8, members 800, items 1200,
loans 6000.

| Check | Action | Bad rows | What it showed / response |
|---|---|---:|---|
| member_id unique | fail | 0 | Two-stage dedup: 24 exact copies removed; 8 same-record pairs (16 rows) collapsed to 8. |
| member join_date parsed | fail | 0 | All three date formats parsed; no unparsed dates. |
| member age_band accepted | fail | 0 | All spellings mapped to the five canonical bands. |
| member membership accepted | fail | 0 | Standard / Junior / Concession only. |
| member postcode present | flag | 32 | Missing postcodes retained (not imputed). |
| member home_branch known | flag | 0 | All member branches resolve. |
| member key conflict after normalisation | fail | 0 | Same member_id rows agreeing after normalisation collapse; disagreeing rows are flagged and retained for review. 0 conflicts here. |
| item_id unique | fail | 0 | No duplicate item IDs. |
| item_type accepted | fail | 0 | Book / DVD / Audiobook; DVD is not title-cased. |
| item replacement_cost present | flag | 24 | Missing costs retained; £ stripped where present. |
| item category recognised | flag | 0 | Unknown spellings fall back to `Unknown`; none left unrecognised here. |
| item key conflict after normalisation | fail | 0 | Same item_id rows compared on the normalised signature; 0 conflicts here. |
| loan_id unique | fail | 0 | 60 exact duplicate rows removed; one row per loan. |
| loan branch resolved | fail | 0 | All loan branch names resolve to a branch_id after strip/upper. |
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
- Item category: Fiction 399, Non-fiction 336, Children 290, Film 122, Reference 53.
- Item type: Book 895, DVD 186, Audiobook 119.

## 3. Gold — reconciliation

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

Headline figures: overall late rate 897 / 5,715 = 15.70%.
G4 excludes 6 negative fines and 3 above-cap fines; blank fines count as £0.

## 4. Automated tests

`pytest` — 24 passed. Covers date/money parsing, non-GBP marker detection,
postcode normalisation, age-band and category mapping, cost parsing, two-stage
deduplication (same-record collapse and conflict retention), branch resolution,
orphan flags, late/valid-return logic, fine flags and the loan-before-join
flag.

## 5. Determinism and raw preservation

- Two clean rebuilds from empty `data/processed/` produced identical gold
  CSV hashes (deterministic re-run).
- Raw files were never modified: raw and bronze CSV bytes match for all four
  tables.

## 6. Issues encountered and fixed

1. **pytest bool identity**: initial tests compared `np.bool_` scalars with
   `is True`/`is False`, which fails on NumPy booleans. Rewrote assertions to
   `bool(...)` comparisons.
2. **pytest cache deadlock**: writing `.pytest_cache/` on the iCloud-synced
   Desktop hit a file-provider lock. Disabled the cache provider in
   `pytest.ini` (`-p no:cacheprovider`).
3. **Date parsing**: dates arrive in ISO, `dd/mm/YYYY` and `dd Mon YYYY`; the
   parser is day-first so ambiguous strings are not read month-first.
4. **Conflict resolution rule**: after exact-row removal, rows sharing a key
   are compared on a normalised signature (parsed dates, canonical labels,
   normalised postcode). Agreeing rows are the same record and collapse to one
   deterministic winner (most non-null fields, then source order). Rows that
   disagree on a substantive field are not merged by order: they are flagged
   `dedup_conflict`, kept for review, and fail the silver check. In this
   dataset 0 such conflicts were found.
5. **Currency assumption**: all amounts are recorded in GBP; bare numbers
   without a symbol are treated as GBP, and any non-GBP symbol/code is flagged
   by bronze rather than parsed silently. No FX conversion is applied in a
   single-currency source.
