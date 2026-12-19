# Tableau build guide (click-by-click)

Gold CSVs live in `data/processed/gold/`. Connect Tableau to the local files;
do not join across sources inside Tableau — each view has its own gold table.

## Connect

1. Open Tableau Desktop.
2. **Connect → Text File**, select the five CSVs in `data/processed/gold/`
   (add them under the same workbook; use the Data Source pane to switch).
3. Confirm field types: counts are measures, `month` / `branch_name` /
   `category` / `item_type` are dimensions.

## Sheet 1 — Loans by month and branch (G1)

Source `loans_by_month_branch.csv`.
- Columns: `month`; Rows: `loans`; Colour: `branch_name`.
- Marks: Line (or Column). Show the July peak 701 and August 656; flag
  December 395 as partial.

## Sheet 2 — Late returns by branch and month (G2)

Source `returns_late_by_branch.csv`:
- Rows: `branch_name`; Columns: `late_rate`; Label: `late_returns`.
- Sort bars by `late_rate` descending.
Source `returns_late_by_month.csv`:
- Columns: `month`; Rows: `late_rate`; Marks: Line.
- Quote overall 897 / 5,715 = 15.70% (`returns_late_by_*`, columns
  `returns`, `late_returns`, `late_rate`).

## Sheet 3 — Category × type composition (G3)

Source `loans_by_category_type.csv`.
- Columns: `category`; Rows: `loans`; Colour: `item_type`; Marks: Stacked
  Bar. Fiction 1,905 and Non-fiction 1,634 are the largest categories.

## Sheet 4 — Fines by branch and category (G4)

Source `fines_by_branch_category.csv`.
- Rows: `branch_name`; Columns: `total_fine_gbp`; Colour: `category`;
  Marks: Stacked Bar. Total £1,451.60; Film £679.00; Children £0.

## Dashboard

- **Dashboard → New Dashboard**, size `1600×1000` or Automatic.
- Drag the four sheets onto a grid; title each with its business question.
- Remove legends that clutter; keep one colour legend per sheet.

## Export screenshots

- **Workbook → Export → Image** for the dashboard, and separately for any
  sheet quoted in the report.
- Save screenshots under `docs/screenshots/` for the submission PDF.

## Figures to quote (with source)

| Figure | Source table · column |
|---|---|
| 6,000 total loans | `loans_by_month_branch.csv` · `loans` |
| 5,715 valid returns, 897 late, 15.70% | `returns_late_by_branch.csv` · `returns`, `late_returns`, `late_rate` |
| Fiction 1,905 / Non-fiction 1,634 / Unknown 30 | `loans_by_category_type.csv` · `loans` |
| £1,451.60 total fines; Film £679.00; Children £0 | `fines_by_branch_category.csv` · `total_fine_gbp` |
