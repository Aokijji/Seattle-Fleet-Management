# Seattle fleet replacement planning

The workbook in outputs/fleet-planning uses the October 20, 2026 PostgreSQL release. Its inputs are illustrative. No procurement quotes, approved budgets or vehicle condition records were supplied.

## Explore the workbook

1. On Assumptions, change budgets in C6:C8, the replacement factor in C9 or annual inflation in C10. C7 also sets the annual forecast allowance. C23:C24 control the comparison inflation rates.
2. Compare the nine alternatives on Funding. These are mutually exclusive. Budget B also drives the individual funding flags on Candidates. Filter the flags to see which assets change between strategies.
3. Forecast separates the snapshot year from the five following years. Its annual shortfalls assume no carryforward of unused funds or unresolved backlog. Do not add the one-time budget scenarios to annual appropriations.
4. On Audit, check that all six differences are zero. Recalculate and save in Excel before a future Power BI refresh.

## What SQL contributes

The installed view public.fleet_replacement_plan selects the maximum full source_updated_at before calculating department rates. It retains the full fleet denominator. An unknown year is missing or nonpositive. The extract checks release consistency and unique IDs. The three cumulative cost columns use positive-cost overdue assets only. The oldest queue breaks ties by ID. The cheapest queue breaks ties by years late and ID. The department queue starts with the largest overdue share, then department code, years late and ID.

A candidate qualifies if its cumulative historical cost times the common multiplier fits the cap. Funding stops at the first unaffordable item in each order. Unpriced assets stay in the remaining count. A uniform multiplier preserves ranking. Asset-specific quotes would require reranking and recalculating thresholds. Historical investment can understate or overstate replacement prices.

## Refresh after another validated release

The delivered workbook is a saved extract. Excel Refresh All alone will not fetch a newer release. For a separate live review, use Excel Data > Get Data > Blank Query > Advanced Editor and paste PlanningAssets.pq. Load to a new worksheet. This query does not replace the workbook formulas.

The included workbook is ready for review in Excel. To regenerate it, install the Python dependencies from `requirements.txt`, configure the root `.env` and populate PostgreSQL. The optional [workbook builder](build.mjs) also requires Node.js and the spreadsheet library listed in its first import. That library is installed separately.

From the project root, install or update the planning view and export the latest release. Omit `--install` when the view is already current.

```powershell
python planning/extract.py --install
if ($LASTEXITCODE -eq 0) { node planning/build.mjs }
```

A rebuild creates a new dated workbook with default assumptions. Transfer any edited inputs deliberately. Check the release against Power BI before using it. On another machine install the view from database/fleet_replacement_plan.sql once and supply the Node package and a local database connection. Keep credentials out of the workbook.

## Power BI handoff

The Decision Support page imports FundingResults, AnnualDemand and PriceSensitivity. StrategyChoice reads distinct priority names from FundingResults so the selector changes the cards while the comparison charts retain every strategy. See the [portfolio walkthrough](Portfolio%20walkthrough.md).

Open `PowerBI-Fleet/Seattle Fleet.pbip` in Power BI Desktop. Under **Home > Transform data > Edit parameters**, set `PlanningWorkbook` to the full local path of `outputs/fleet-planning/Seattle Fleet Replacement Planning.xlsx` or the new dated workbook. All four Excel queries share this parameter.

The first two pages read the latest release from `public.active_fleet` in `seattle_fleet` on `localhost:5432`. Configure the PostgreSQL connection for your machine before refreshing. A new database release can leave Decision Support behind. Confirm the workbook and database refer to the same release before comparing pages.

| Table | One row per | Important filter |
|---|---|---|
| FundingResults | Budget and priority order | Select one budget and one order for totals |
| AnnualDemand | Due year | Years ahead 1 through 5 for future demand |
| PriceSensitivity | Annual inflation assumption | Choose one price path. Year 1 is the year after the snapshot |
| PlanningAssets | Asset in the three planning groups | Optional supporting detail only |

Keep the three summary tables separate. Joining them on snapshot date alone would multiply totals. Verify Power BI's fleet visuals use the same single release before comparing them to the workbook. The SQL view selects one release independently of report filters.
