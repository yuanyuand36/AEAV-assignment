# Dashboard specification

Four business questions, each mapped to a gold table and columns. Keep the
dashboard simple: one view per question, figures traceable to named tables.

## Q1 — Loan volume by month and branch

- **Source**: `loans_by_month_branch.csv`
- **Grain**: month × branch
- **Fields**: `month` (x), `branch_name` (colour/series), `loans` (measure)
- **Chart**: line or grouped column, loans over the 12 months by branch.
- **What to note**: July (701) and August (656) are the peaks; December (395)
  is a partial month and is not directly comparable with full months.

## Q2 — Late returns by branch and month

- **Source**: `returns_late_by_branch.csv`, `returns_late_by_month.csv`
- **Grain**: branch / month
- **Fields**: `branch_name` or `month` (x), `returns`, `late_returns`,
  `late_rate`
- **Chart**: bar of `late_rate` by branch, with `late_returns` labelled;
  line of `late_rate` by month.
- **What to note**: overall 897 / 5,715 = 15.70%; rates describe lateness
  against the library's own `due_date`, not customer expectation. The
  denominator is valid returns only.

## Q3 — Composition by category and item type

- **Source**: `loans_by_category_type.csv`
- **Grain**: category × item_type
- **Fields**: `category`, `item_type`, `loans`
- **Chart**: stacked bar by category, segmented by `item_type` (or treemap).
- **What to note**: Fiction 1,905 and Non-fiction 1,634 lead; `Unknown` (30)
  are loans whose item could not be matched.

## Q4 — Fines by branch and category

- **Source**: `fines_by_branch_category.csv`
- **Grain**: branch × category
- **Fields**: `branch_name`, `category`, `loans`, `total_fine_gbp`
- **Chart**: bar of `total_fine_gbp` by branch, segmented by category.
- **What to note**: total £1,451.60 over 5,991 loans; Film £679.00 is the
  largest category; Children attracts no fines; negative and above-cap fines
  were excluded. These are charged fines, not cash actually collected.

## Stated limitations (report)

- First and last months are partial; monthly trends are directional.
- Late rate is against the library's own estimated due date.
- Fines are charged amounts, not cash received; vouchers/rounding are not
  modelled here.
- Loans with unknown items sit under `Unknown` so totals still reconcile.
