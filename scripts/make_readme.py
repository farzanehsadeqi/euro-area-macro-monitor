"""Regenerate README.md with the latest data summary."""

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

stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

readme = f"""# Automated Macroeconomic Intelligence Platform — Euro Area & United States

**The question this answers:** how do you keep euro area and US macroeconomic
indicators under automatic watch, and notice when something meaningful shifts?

Answering it by hand means visiting three statistical agencies, reconciling
three different formats, and remembering to look. This project does it on a
schedule instead, and tests the result so that a series which quietly stops
updating is caught rather than plotted.

This data analysis tool visits major economic websites daily to download and organize the latest rates and financial indices, enabling you to use them for market analysis, research, or financial programming. 
Automated ETL pipeline collecting macro and financial indicators from the
ECB Data Portal, Eurostat, and FRED. Using GitHub Actions, this program is configured to run automatically every day without manual intervention, ensuring the latest statistics and figures are always kept up to date.

**Last updated:** {stamp}
**Observations stored:** {len(df):,}

## How it is built

![Architecture](docs/images/architecture.svg)

## The dashboard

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
are in `powerbi/`.

## Indicators

Six series covering monetary policy, prices and the exchange rate on both
sides of the Atlantic.

- `eur_usd` : ECB daily euro reference exchange rate, US dollars per euro
- `ecb_policy_rate` : ECB main refinancing operations rate, the euro area policy rate
- `hicp_euro_area` : euro area HICP inflation, annual rate of change in percent
- `unemployment_euro_area` : euro area unemployment rate, seasonally adjusted
- `us_cpi` : US Consumer Price Index, all urban consumers, index 1982-84 = 100
- `us_fed_funds_rate` : US effective federal funds rate, the US policy rate

| Series | Source | Frequency | Latest date | Latest value |
|---|---|---|---|---|
{table}

Note on coverage: the two euro area series are not built on the same
population. `hicp_euro_area` uses `EA`, the changing-composition aggregate,
which means the euro area as it stood on each date — eleven countries in
1999, twenty today. `unemployment_euro_area` uses `EA21`, a fixed
twenty-one-member aggregate applied to the whole history. Over a long window
that is a changing population compared against a constant one.

## How it works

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

Each observation carries a `vintage_date` recording when that figure was first
published, so later revisions do not silently rewrite history.

## Analytical layer

The Parquet store is modelled into a star schema with dbt running on DuckDB:
one fact table (`fct_observations`, one row per indicator per date) and three
dimensions (`dim_indicator`, `dim_region`, `dim_date`), plus a flat monthly
comparison table for the dashboard.

Twenty-four tests run on every build. Beyond the usual uniqueness and
referential checks, they cover plausible value ranges, gaps in the daily
series, implausible day-on-day jumps, and — the one that matters most — any
series that has silently stopped updating.

The dimension tables are generated from `config.py`, so adding an indicator
takes one entry there and no model changes.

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
dbt test --profiles-dir .          # 24 data quality tests
cd ..

python scripts/export_for_bi.py    # write data/bi/*.csv for Power BI
python scripts/make_charts.py
```

A FRED API key is free from https://fredaccount.stlouisfed.org/apikeys
The ECB and Eurostat sources need no key.

## Charts

One line chart per series, plotted on a linear scale over the full stored
history. Each series keeps its own vertical scale, so the charts show the
shape of each indicator.
Becareful: charts are regenerated on every pipeline run, because they always reflect the data currently in the Parquet. So it would be change daily running! 

{charts}

## Development log

See [docs/setup-log.md](docs/setup-log.md) for the build history, design
decisions, and problems you may encounter.
"""

Path("README.md").write_text(readme, encoding="utf-8")
print(f"README.md updated ({len(readme)} characters)")