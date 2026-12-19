# Prompt log — Student 5791377 (Appendix B)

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
