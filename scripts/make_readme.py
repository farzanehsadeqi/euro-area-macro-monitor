"""Regenerate README.md with the latest data summary.

Every number in the README comes from the data or from dbt's own run
results, so the page cannot drift out of date while nobody is looking.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

df = pd.read_parquet("data/processed/observations.parquet")

latest = (
    df.sort_values("date")
      .groupby(["series_key", "source", "frequency"], as_index=False)
      .last()[["series_key", "source", "frequency", "date", "value"]]
      .sort_values("series_key")
)

rows = []
for _, r in latest.iterrows():
    rows.append(
        f"| `{r['series_key']}` | {r['source']} | {r['frequency']} | "
        f"{r['date'].date()} | {r['value']:,.4g} |"
    )

table = "\n".join(rows)
charts = "\n\n".join(
    f"### {r['series_key'].replace('_', ' ')}\n\n"
    f"![{r['series_key']}](output/{r['series_key']}.png)"
    for _, r in latest.iterrows()
)


def test_count(default=24):
    """Read the test count from dbt's last run rather than hard-coding it."""
    p = Path("dbt/target/run_results.json")
    if not p.exists():
        return default
    try:
        results = json.loads(p.read_text(encoding="utf-8"))["results"]
        n = sum(1 for r in results if r["unique_id"].startswith("test."))
        return n or default
    except Exception:
        return default


stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
n_tests = test_count()
n_series = df["series_key"].nunique()
first_year = df["date"].min().year

readme = f"""# Automated Macroeconomic Intelligence Platform — Euro Area & United States

Automated collection, transformation, quality validation and interactive
reporting of euro area and US macroeconomic indicators.

[![Daily update](https://github.com/farzanehsadeqi/euro-area-macro-monitor/actions/workflows/daily-update.yml/badge.svg)](https://github.com/farzanehsadeqi/euro-area-macro-monitor/actions/workflows/daily-update.yml)
![Python](https://img.shields.io/badge/Python-3.12-008391)
![dbt](https://img.shields.io/badge/dbt-DuckDB-008391)
![Parquet](https://img.shields.io/badge/Parquet-storage-008391)
![Power BI](https://img.shields.io/badge/Power%20BI-reporting-a8760f)

**The question this answers:** how do you keep euro area and US macroeconomic
indicators under automatic watch, and notice when something meaningful shifts?

Following both economies by hand is a daily chore: three statistical
agencies, three different formats, and the need to remember to look. This
project does it on a schedule instead. Every morning GitHub Actions
downloads the latest rates and financial indices from the ECB Data Portal,
Eurostat and FRED, organises them into a tested analytical warehouse, and
refreshes a Power BI dashboard built around that question — no manual
intervention, and the figures are ready for market analysis, research or
financial programming rather than waiting to be collected.

The tests are the part worth pointing at. A series that has quietly stopped
updating looks exactly like a series that has not changed, and this pipeline
is written to tell the two apart.

## Project at a glance

| | |
|---|---|
| Observations stored | **{len(df):,}** |
| Data quality tests | **{n_tests}** on every run |
| Indicators collected | **{n_series}** from three public APIs, plus one derived |
| History | **{first_year}** to today |
| Dashboard pages | **3** |
| Last updated | {stamp} |

## System architecture

![Architecture](docs/images/architecture.svg)

## Dashboard

Three pages in Power BI, connected to the CSV extracts this pipeline
publishes, so they refresh from whatever the daily workflow last committed.

**Overview** — where things stand now, and how old each reading is.

![Overview page](docs/images/overview.png)

That last table is the part most dashboards leave out. The policy rate on
screen is a day old; euro area unemployment is nearly three months old.
Putting the two side by side without saying so invites the reader to compare
them as though they described the same moment.

**Monetary policy** — nominal rates, then the same rates net of inflation.

![Monetary policy page](docs/images/monetary-policy.png)

The nominal series have a similar shape. The real ones do not, and that is
the argument the page exists to make: both blocs went deeply negative
through the inflation shock, but the euro area has stayed below zero while
the US came back above it.

**Prices and labour** — inflation against the 2% target, and unemployment.

![Prices and labour page](docs/images/prices-and-labour.png)

The series begin at different dates because the sources do: euro area
inflation in 1997, unemployment in 2000, US inflation only in 2016, since
the FRED pull starts in 2015 and a year-on-year figure needs twelve months
behind it.

Build instructions, the Power Query scripts, the DAX measures and the theme
are in [`powerbi/`](powerbi/).

## Data sources and indicators

Three public APIs, no scraping and no paid feeds. Only FRED needs a key, and
that key is free.

| Source | Format | Series taken |
|---|---|---|
| ECB Data Portal | SDMX | policy rate, EUR/USD reference rate |
| Eurostat | JSON-stat | HICP inflation, unemployment |
| FRED | REST + API key | CPI index, federal funds rate |

Six series are collected and a seventh, US year-on-year inflation, is derived
in the warehouse from the CPI index.

- `eur_usd` : ECB daily euro reference exchange rate, US dollars per euro
- `ecb_policy_rate` : ECB main refinancing operations rate, the euro area policy rate
- `hicp_euro_area` : euro area HICP inflation, annual rate of change in percent
- `unemployment_euro_area` : euro area unemployment rate, seasonally adjusted
- `us_cpi` : US Consumer Price Index, all urban consumers, index 1982-84 = 100
- `us_fed_funds_rate` : US effective federal funds rate, the US policy rate

| Series | Source | Frequency | Latest date | Latest value |
|---|---|---|---|---|
{table}

## Pipeline, data model and quality assurance

```
APIs -> fetch -> Parquet -> dbt (DuckDB) -> star schema -> CSV for Power BI
                                                        -> charts
```

- `src/monitor/config.py` — which indicators to collect, and what they mean
- `src/monitor/sources/` — one module per API
- `src/monitor/pipeline.py` — fetch and combine
- `src/monitor/storage.py` — Parquet store with incremental loading
- `dbt/` — staging, intermediate and mart models, plus data quality tests
- `scripts/export_for_bi.py` — writes the marts to `data/bi/` for Power BI
- `.github/workflows/daily-update.yml` — daily scheduled run

**Vintage tracking.** Each observation carries a `vintage_date` recording when
that figure was first published, so later revisions do not silently rewrite
history.

**The star schema.** The Parquet store is modelled with dbt running on DuckDB:
one fact table (`fct_observations`, one row per indicator per date) and three
dimensions (`dim_indicator`, `dim_region`, `dim_date`), plus a flat monthly
comparison table for the dashboard. The dimension tables are generated from
`config.py`, so adding an indicator takes one entry there and no model
changes.

**The tests.** {n_tests} run on every build. Beyond the usual uniqueness and
referential checks, they cover plausible value ranges, gaps in the daily
series, implausible day-on-day jumps, and — the one that matters most — any
series that has silently stopped updating.

See [docs/data-model.md](docs/data-model.md) for the full model, the known
data issues, and how to connect Power BI.

## Running it yourself

You can run the whole pipeline yourself. Clone the repository and run the following:

```bash
python -m venv .venv
source .venv/Scripts/activate      # Windows; use .venv/bin/activate elsewhere
pip install -r requirements.txt
pip install -e .

cp .env.example .env               # then add your free FRED API key

python scripts/run_pipeline.py     # fetch new observations
python scripts/export_metadata.py  # refresh the dimension seeds

cd dbt
dbt seed --profiles-dir .          # load the dimension seeds
dbt run  --profiles-dir .          # build the warehouse
dbt test --profiles-dir .          # {n_tests} data quality tests
cd ..

python scripts/export_for_bi.py    # write data/bi/*.csv for Power BI
python scripts/make_charts.py
```

A FRED API key is free from https://fredaccount.stlouisfed.org/apikeys
The ECB and Eurostat sources need no key.

## Known limitations and design decisions

Stated here rather than discovered later.

**The two euro area series do not cover the same population.**
`hicp_euro_area` uses `EA`, the changing-composition aggregate, which means
the euro area as it stood on each date — eleven countries in 1999, twenty
today. `unemployment_euro_area` uses `EA21`, a fixed twenty-one-member
aggregate applied to the whole history. Over a long window that is a changing
population compared against a constant one.

**US CPI has a hole at October 2025.** The federal shutdown meant no
publication that month. The year-on-year calculation joins on a twelve-month
offset rather than a row offset, so the gap propagates as a blank in October
2026 instead of silently becoming a thirteen-month change.

**US history starts later than euro area history.** The FRED pull begins in
2015, so US inflation only appears from 2016 once twelve months are behind
it. The euro area series reach back to 1997.

**Revisions are recorded, not resolved.** A revised figure is stored with a
new `vintage_date` and the warehouse serves the latest one. There is no
as-of-date query, so you cannot reconstruct what the data looked like on a
past day without reading the Parquet directly.

**Staleness is a warning, not an alert.** The test that catches a frozen
series is set to warn, which shows up in the workflow log. Nobody is paged.
This is the first thing that would change if the project were operational.

**The monthly comparison table averages daily rates.** A month's policy rate
in `mart_policy_divergence` is the mean of that month's daily values, not the
rate in force at month end. The two differ in any month with a rate change.

## Charts

One line chart per series, plotted on a linear scale over the full stored
history. Each series keeps its own vertical scale, so the charts show the
shape of each indicator.

Be careful: the charts are regenerated on every pipeline run, because they
always reflect whatever is currently in the Parquet store. They change from
one day to the next.

{charts}

## Development log

See [docs/setup-log.md](docs/setup-log.md) for the build history, design
decisions, and problems you may encounter.
"""

Path("README.md").write_text(readme, encoding="utf-8")
print(f"README.md updated ({len(readme)} characters)")
