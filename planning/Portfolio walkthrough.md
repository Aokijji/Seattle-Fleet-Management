# Seattle fleet replacement planning

**What does the city gain or give up when it changes the order in which it replaces overdue assets?**

Using Seattle's [Active Fleet Complement](https://data.seattle.gov/City-Administration/Active-Fleet-Complement/enxu-fgzb) for October 20, 2026, I compared three funding strategies under the same budget. The analysis uses estimated replacement dates as a signal for review. The registry does not establish mechanical condition or operational urgency.

## A two-minute demonstration

1. **Fleet Overview** — Start with the 4,244 assets. Select a department to demonstrate how equipment mix and model-year age change. Clear the selection. Recorded in-service cost measures historical investment.
2. **Planning Priorities** — Show how 774 assets were past the estimated year, 224 were due that year, and 1,664 were due over the next five years. Another 155 had no usable year and 1,427 were outside the window. Explain how blank and zero years would distort the backlog.
3. **Decision Support** — Select $25 million. Switch between Most overdue and Lowest cost while watching the funded and remaining counts. Compare the two bar charts to see the trade-off.

| Priority at $25 million | Funded | Remaining | Funded at least six years overdue |
|---|---:|---:|---:|
| Most overdue | 271 | 503 | 173 |
| Lowest cost | 502 | 272 | 129 |
| Department share | 278 | 496 | 116 |

**Interpretation.** Lowest cost funds 231 more assets than most overdue. It reaches 44 fewer assets that are at least six years past their estimated replacement year. The strategy choice depends on whether management prioritizes volume or the oldest backlog. A practical next step is to obtain condition, utilization, service criticality and current quotes before selecting individual assets.

## Explain the assumptions

- PostgreSQL selects the latest full release and ranks assets by years late, cost and departmental overdue share. The department denominator includes all assets in that department. Excel uses each order's cumulative cost to determine which purchases fit. A strict queue stops at the first unaffordable asset.
- Excel multiplies historical cost by 1.25 to estimate a current replacement price. No purchase quote or approved city budget is implied. The backlog includes 26 assets without a usable price. They remain unfunded.
- The separate 2027–2031 forecast applies 3% annual growth to newly scheduled assets. It estimates $202.35 million for 1,615 priced assets, with 49 more awaiting prices. Against $25 million each year, annual shortfalls total $77.35 million. The largest modeled year is 2030 at $49.56 million. The growth comparison spans $184.89 million at 0% to $214.78 million at 5%.
- Power BI reads the saved Excel results. The backlog selector changes only the one-time allocation. Changing Budget B in Excel also changes the annual allowance. The priority selector controls the cards while both comparison charts retain all three strategies.

## Before sharing

Use the [model refresh guide](README.md) to align releases. Confirm the snapshot dates match across all pages. The workbook uses an extract and the report uses a local Excel file path and PostgreSQL connection. Repoint those sources on another computer. Keep credentials, local caches and personal paths out of any public repository. Review the exported report and screenshots before publishing.
