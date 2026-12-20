# Seattle Fleet Management

**If Seattle had $25 million to address its fleet replacement backlog, which assets should it fund first?**

I built a pipeline that collects Seattle's public fleet records, checks each release before storing it in PostgreSQL, and turns estimated replacement years into a budget planning exercise. The project follows two decisions a fleet manager could face. How much of the existing backlog can a fixed budget cover? How much funding might newly scheduled replacements require over the next five years?

[Explore the dashboard](#power-bi-walkthrough) · [Download the Excel model](outputs/fleet-planning/Seattle%20Fleet%20Replacement%20Planning.xlsx?raw=true) · [Review the SQL](database/fleet_replacement_plan.sql) · [Run the project](#run-the-project)

## What I found

The October 20, 2026 release of Seattle's [Active Fleet Complement](https://data.seattle.gov/City-Administration/Active-Fleet-Complement/enxu-fgzb/about_data) contained **4,244 assets** across 18 departments. Of those, **774 had passed their estimated replacement year**. I compared three ways to spend the same hypothetical $25 million on that group.

| Which assets go first? | Assets funded | Still waiting | Funded at least 6 years overdue |
|---|---:|---:|---:|
| Most years overdue | 271 | 503 | **173** |
| Lowest estimated cost | **502** | 272 | 129 |
| Departments with the highest overdue share | 278 | 496 | 116 |

**Choosing the lowest cost first funds 231 more assets, but reaches 44 fewer assets that are at least six years overdue.** A manager focused on reducing the number of outstanding replacements would favor the lowest-cost approach. A manager concerned about long delays would have a reason to review the most overdue assets first.

Before recommending purchases, I would check condition, utilization, service criticality and current quotes, starting with the 26 overdue assets that lack usable cost data. An estimated replacement year alone cannot establish whether an asset is unsafe or should be retired.

## Power BI walkthrough

### 1. Fleet Overview

Start with the size and composition of the fleet. Select a department to see how its equipment types, fuel mix and model-year age distribution compare with the full fleet. The **$435.59 million** card sums recorded in-service costs. It represents historical investment and cannot be used as a current replacement quote or maintenance expense.

![Fleet Overview showing the fleet totals, fuel mix, replacement year coverage, equipment types, model-year age and department shares](assets/fleet-overview.png)

### 2. Planning Priorities

Clear the department selection and compare the three time periods. DAX uses the year of the snapshot so the classifications stay consistent when someone opens the report later.

| Estimated replacement year | Assets | Planning question |
|---|---:|---|
| Before 2026 | 774 | Where are the longest delays? |
| 2026 | 224 | Which equipment types are due this year? |
| 2027–2031 | 1,664 | Which years have the most scheduled replacements? |
| After 2031 | 1,427 | What falls beyond the five-year window? |
| Missing or nonpositive | 155 | Which records need a usable year? |

![Planning Priorities comparing past-due assets, current-year demand, upcoming years and departmental concentrations](assets/planning-priorities.png)

### 3. Decision Support

Set **Backlog budget** to **$25,000,000** and switch **Priority for funding cards** from **Most overdue** to **Lowest cost**. The cards show the selected outcome. The comparison charts keep all three strategies visible.

The annual forecast is a separate decision. With 3% annual price growth, the model estimates **$202.35 million** for 1,615 priced assets due in 2027–2031. Another 49 scheduled assets lack prices. At $25 million per year, modeled annual shortfalls total **$77.35 million**. The peak is **2030**, with $49.56 million in estimated demand.

![Decision Support showing funding trade-offs, the annual budget comparison and five-year price sensitivity](assets/decision-support.png)

## How the data moves

```mermaid
flowchart TD
    A[Seattle Open Data API] --> B[Python ingestion and validation]
    S[Airflow weekly schedule] --> B
    B --> C[(PostgreSQL active_fleet)]
    C -->|Latest release| D[Power BI Fleet Overview and Planning Priorities]
    C --> E[SQL replacement planning view]
    E --> F[Python extract and workbook builder]
    F --> G[Excel funding and forecast model]
    G -->|Saved results| H[Power BI Decision Support]
```

1. **Identify the release.** The [API client](ingestion/api_client.py) reads the source update timestamp. The [ingestion job](ingestion/ingest.py) skips releases already stored and checks the timestamp again after downloading the records. It rejects a changed release or a response that reaches the 10,000-row request limit.
2. **Validate and load.** Python excludes the cost-only summary row and validates equipment records with [Pydantic](ingestion/pydantic_models.py). It retries blank optional dates and numbers as missing values. Unresolved validation failures produce a local error file and roll back the entire load. The [PostgreSQL schema](database/schema.sql) allows each equipment ID once per release while retaining earlier snapshots.
3. **Describe the latest fleet.** Power Query selects the latest full source timestamp from `public.active_fleet`. The [Power BI model](PowerBI-Fleet/Seattle%20Fleet.SemanticModel/definition/tables/public%20active_fleet.tmdl) calculates age bands, replacement status and measures that respond to report filters.
4. **Rank replacement candidates.** The [SQL view](database/fleet_replacement_plan.sql) calculates each department's overdue share using its entire fleet as the denominator. Window functions then calculate running costs for three different orders of priced, overdue assets.
5. **Test budgets in Excel.** The [extract](planning/extract.py) checks for duplicate IDs and mixed releases. The [workbook builder](planning/build.mjs) prepares the candidate list and formulas. Excel compares each running cost, adjusted by the replacement factor, with the selected budget. Each queue stops at the first unaffordable asset.
6. **Present the results.** Power BI imports the saved Excel tables `FundingResults`, `AnnualDemand` and `PriceSensitivity`. A separate selector reads strategy names from `FundingResults`. Keeping the tables separate prevents duplicate totals across budgets, years and growth rates.

## Historical snapshots and source updates

Airflow checks Seattle's API every Monday at 9 AM Eastern. If Seattle updates the fleet once a month, the first successful check after each update captures that release. Later checks skip it until the source timestamp changes. The pipeline can only capture releases available when it checks, so it can miss intermediate updates between runs.

PostgreSQL stores a complete validated snapshot for each new `source_updated_at`. The unique key `(source_updated_at, equip_id)` lets the same asset appear once in each release. If its department or estimated replacement year changes, the earlier record remains available for comparison.

### Example of a monthly comparison

The portfolio uses one observed snapshot. These fictional equipment IDs illustrate what comparing two releases by `equip_id` could reveal.

| Equipment ID | October | November | Interpretation |
|---|---|---|---|
| 1001 | Due 2028 | Due 2028 | Replacement year unchanged |
| 1002 | Due 2027 | Absent | No longer listed in the active fleet |
| 1003 | Due 2027 | Due 2029 | Estimated replacement moved back two years |
| 1004 | Absent | Due 2031 | Newly listed in the active fleet |

An asset disappearing from the dataset does not establish that it was sold or retired. Confirm the reason with fleet records before drawing conclusions.

**What updates in the dashboard?** On refresh, Fleet Overview and Planning Priorities select only the latest release so an asset is counted once. The SQL planning view uses the same rule. Decision Support reads a saved Excel model, so rebuild the workbook for the new release and refresh Power BI before comparing all three pages.

## Excel planning model

The [workbook](outputs/fleet-planning/Seattle%20Fleet%20Replacement%20Planning.xlsx) includes five sheets. Open **Assumptions** to change inputs, **Funding** and **Forecast** to compare results, **Candidates** to inspect individual assets, and **Audit** to reconcile totals. The budgets and price assumptions are illustrative. Seattle supplied the fleet records only.

<details>
<summary><strong>Assumptions</strong> — Change the budgets and pricing inputs</summary>

The default model estimates today's replacement price at 1.25 times recorded in-service cost. Change the three budgets in C6:C8, the multiplier in C9 or annual price growth in C10. Budget B in C7 also sets the annual forecast allowance.

![Excel Assumptions sheet showing editable budgets, replacement factor, growth rates and source checks](assets/excel-assumptions.png)

</details>

<details>
<summary><strong>Funding</strong> — Compare nine backlog scenarios</summary>

Three budgets of $10 million, $25 million and $50 million each use the same three priority orders. Each row is an alternative. On Candidates, filter the Budget B funding flags to see which assets change between strategies.

![Excel Funding sheet comparing nine budget and priority combinations](assets/excel-funding.png)

</details>

<details>
<summary><strong>Forecast</strong> — Test the effect of rising prices</summary>

The five-year estimate ranges from $184.89 million at 0% growth to $214.78 million at 5%. The forecast covers newly scheduled assets only. It excludes the existing backlog and snapshot year. Unused funds and unmet demand do not carry into later years.

![Excel Forecast sheet showing annual replacement costs, funding gaps and three price paths](assets/excel-forecast.png)

</details>

## Run the project

The screenshots and saved workbook are available without a database. To reproduce the pipeline, use the following PowerShell commands from the repository root after cloning. The example uses Python 3.12, PostgreSQL with `psql` on PATH and a local database named `seattle_fleet`. Excel and Power BI Desktop are needed for interactive review. Docker Desktop with Linux containers is optional for scheduling.

### 1. Configure Python and PostgreSQL

```powershell
git clone https://github.com/Aokijji/Seattle-Fleet-Management.git
Set-Location Seattle-Fleet-Management
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

On first setup, edit `.env` with your PostgreSQL host, port, database, user and password. Preserve existing environment files and keep credentials out of Git. The following commands assume the default local `postgres` role. Create the database and table once on a fresh installation.

```powershell
createdb -U postgres seattle_fleet
psql -U postgres -d seattle_fleet -v ON_ERROR_STOP=1 -f database/schema.sql
```

### 2. Load and verify a release

```powershell
python -m unittest discover -s tests -v
python -m benchmarking.run
python planning/extract.py --install
```

The tests run offline. The benchmark contacts Seattle's API and records status and timings in `benchmarking/runs.json`. Expect `success` for a new release and `skipped` on an unchanged rerun. Inspect `data/errors/` for unresolved validation failures. The extract installs or updates the SQL view and writes local workbook inputs to `planning/.build/data.json`.

Run this query in PostgreSQL to verify one row per asset in the latest release. A newer release can produce different results from the screenshots.

```sql
SELECT snapshot_date, source_updated_at,
       COUNT(*) AS fleet_rows,
       COUNT(DISTINCT equip_id) AS unique_assets,
       COUNT(*) FILTER (WHERE status = 'Past Due') AS past_due
FROM public.fleet_replacement_plan
GROUP BY snapshot_date, source_updated_at;
```

For the illustrated release, both counts should equal 4,244 and the past-due count should equal 774.

### 3. Schedule ingestion with Apache Airflow

The [DAG](airflow/dags/seattle_fleet.py) checks for a new release **Mondays at 9 AM Eastern** (`America/New_York`). It starts paused with catchup disabled, one active run and no automatic task retries. Airflow schedules ingestion only. Workbook generation and Power BI refresh are separate steps.

1. Start Docker Desktop. From the project root, run `Copy-Item airflow/.env.example airflow/.env` once. Follow the [Airflow setup guide](airflow/README.md) to generate the Fernet key and JWT secret and set the administrator password. Keep the root `.env` for the fleet database.
2. Run the following commands in order. Wait for initialization to finish successfully before starting the services.

```powershell
Push-Location airflow
docker compose config --quiet
docker compose build
docker compose up airflow-init
docker compose up -d
docker compose ps
docker compose exec airflow-scheduler airflow dags list-import-errors
Pop-Location
```

3. Open [Airflow locally](http://localhost:8080), sign in as `airflow` with your configured password, and trigger `seattle_fleet_ingestion`. Verify the task log and row count, then unpause the DAG for weekly runs. Keep Docker and PostgreSQL running at the scheduled time. Avoid running the local benchmark concurrently.

The containers reach the host fleet database through `host.docker.internal`. The Compose PostgreSQL service stores Airflow metadata separately. Two manual Airflow checks of the illustrated release returned `skipped` with 4,244 rows and no duplicate asset keys. A scheduled load of a new release remains unverified.

### 4. Prepare the workbook and refresh Power BI

- **Review the saved scenario.** Open the included workbook in Excel. After changing inputs, recalculate, confirm all six differences on **Audit** are zero and save. Worksheet filters only hide rows. The saved output tables and Power Query transformations determine what Power BI imports.
- **Use a newer release.** Run `python planning/extract.py` followed by `node planning/build.mjs`. The optional rebuild requires Node.js and the spreadsheet library imported by [the builder](planning/build.mjs). The builder writes a dated workbook with default assumptions. Excel's Refresh All cannot replace the saved extract. See the [planning guide](planning/README.md) for details.
- **Connect the report.** Open [Seattle Fleet.pbip](PowerBI-Fleet/Seattle%20Fleet.pbip) from the cloned folder in Power BI Desktop. Under **Home → Transform data → Edit parameters**, set `PlanningWorkbook` to the full local path of the selected workbook. Configure the PostgreSQL connection for `localhost:5432` and `seattle_fleet`, or adjust the source for your server. Select **Refresh**.
- **Check release alignment.** Compare the workbook's source date with the dashboard dates before interpreting the results. A database refresh can advance the first two pages while Decision Support still reflects an older workbook. The repository excludes local Power BI caches and database credentials.

For a short presentation, follow the [two-minute walkthrough](planning/Portfolio%20walkthrough.md).
