# Data model and BI layer

## Pipeline

```
ECB / Eurostat / FRED APIs
        |  src/monitor/            incremental fetch, vintage tracking
        v
data/processed/observations.parquet        <- committed, source of truth
        |  dbt (DuckDB)            staging -> intermediate -> marts
        v
data/warehouse.duckdb                      <- rebuilt, not committed
        |  scripts/export_for_bi.py
        v
data/bi/*.csv                              <- committed, read by Power BI
```

Everything from the Parquet file onward is rebuilt on each run, so the only
state that persists is the observation store itself.

## Star schema

One fact table, three dimensions.

**`fct_observations`** — grain: one row per indicator per observation date.

`vintage_date` is an attribute, not part of the grain. The storage layer keeps
the currently published figure and the date it was first seen, not the full
revision history, so the table answers *"was this figure revised recently?"*
but not *"what was published last March?"*. `int_observations` deduplicates
defensively, so if the storage layer ever starts retaining revisions the marts
keep showing the latest without any other change.

**`dim_indicator`** — one row per indicator, generated from `config.py` through
a dbt seed. Adding an indicator means one entry in `config.py` and a re-run of
`scripts/export_metadata.py`; no model changes.

The field that matters most downstream is `measure_type`:

| value | meaning | comparable across regions? |
|---|---|---|
| `rate` | percent | yes |
| `index` | index level against a base period | no |
| `ratio` | bilateral price | not a regional measure |

This is what stops `us_cpi` (an index around 334) being plotted against
`hicp_euro_area` (a rate around 2) as though they were the same thing.

**`dim_region`** — two rows, EA and US. A thin dimension, and worth being
straight about: with two members it is a conformed slicer rather than a
genuine hierarchy. It carries `inflation_target_pct`, which the target-gap
measures use.

The exchange rate is bilateral and belongs to neither bloc alone. It is
assigned to EA because it is the ECB's reference rate, and `geo_coverage`
records that it is a cross-rate.

**`dim_date`** — a continuous daily calendar spanning the data. Power BI needs
one for time intelligence; without it, year-on-year measures break on any gap.

## Intermediate layer

`int_us_cpi_yoy` is the only model carrying real economic content. US CPI is
published as an index while the euro area series is already an annual rate, so
the two are not comparable until the index is converted.

It joins on a twelve-month date offset rather than using `lag(12)`. That
distinction is not academic: US CPI for October 2025 was never published
because of the federal shutdown, and `lag(12)` would have silently reported a
thirteen-month change as if it were annual. The offset join produces no row
instead, which is correct.

## Data quality

Generic dbt tests cover uniqueness, nullability, referential integrity and
accepted values. The tests worth describing are the domain ones:

| test | catches |
|---|---|
| `assert_fct_grain_is_unique` | the declared grain being violated |
| `assert_no_future_observations` | date parsing or timezone errors |
| `assert_vintage_not_before_observation` | a figure published before its period |
| `assert_values_within_plausible_range` | a decimal shift or a unit change at the source |
| `assert_no_long_gaps_in_daily_series` | the pipeline missing a stretch of days |
| `assert_no_implausible_daily_jumps` | a bad parse in the exchange rate |
| `assert_series_not_stale` | **a source that silently stops updating** |

The last one is the important one. A pipeline that keeps running, keeps
passing its tests and keeps committing, while one series quietly stops
advancing, is the failure this project is most exposed to — and it had already
happened: `hicp_euro_area` stopped returning new observations after December
2025 and nothing noticed for two and a half months.

It is configured to warn rather than fail. A stale upstream source is not a
reason to block every other series from updating.

## Known issues

**`hicp_euro_area` is frozen at December 2025.** The likely cause is that
Eurostat retired the `EA20` aggregate when the twenty-first member joined;
`une_rt_m` already only accepts `EA21`. To confirm and fix:

```bash
python scripts/check_sources.py
```

That lists the geo codes each Eurostat dataset currently publishes. If `EA20`
is gone, change `filters` for `hicp_euro_area` in `src/monitor/config.py` and
update `geo_coverage` to match.

**Euro area aggregates differ between series.** Inflation is published for
EA20 and unemployment for EA21, so the two do not cover an identical set of
countries. `dim_indicator.geo_coverage` records this per series rather than
leaving it implicit.

## Connecting Power BI

The CSV extracts are committed, so Power BI can read them from the
repository's raw URLs and will pick up whatever the daily workflow last
published. No gateway and no local file path.

```
https://raw.githubusercontent.com/farzanehsadeqi/euro-area-macro-monitor/main/data/bi/fct_observations.csv
https://raw.githubusercontent.com/farzanehsadeqi/euro-area-macro-monitor/main/data/bi/dim_indicator.csv
https://raw.githubusercontent.com/farzanehsadeqi/euro-area-macro-monitor/main/data/bi/dim_region.csv
https://raw.githubusercontent.com/farzanehsadeqi/euro-area-macro-monitor/main/data/bi/dim_date.csv
https://raw.githubusercontent.com/farzanehsadeqi/euro-area-macro-monitor/main/data/bi/mart_policy_divergence.csv
```

In Power BI Desktop: *Get data → Web*, paste a URL, repeat for each table.

**Relationships to create** — all one-to-many, single direction, from the
dimension to the fact:

- `dim_date[date_key]` → `fct_observations[observation_date]`
- `dim_indicator[indicator_key]` → `fct_observations[indicator_key]`
- `dim_region[region_key]` → `fct_observations[region_key]`

Mark `dim_date` as the date table (*Table tools → Mark as date table*).
`mart_policy_divergence` stays unrelated to the others; it is a flat
presentation table and relating it would create ambiguous paths.

## DAX measures

```dax
Latest Value =
VAR LastDate = MAX ( fct_observations[observation_date] )
RETURN CALCULATE (
    SUM ( fct_observations[value] ),
    fct_observations[observation_date] = LastDate
)
```

```dax
Policy Rate Spread (EA - US) =
VAR EA = CALCULATE ( [Latest Value], dim_indicator[indicator_key] = "ecb_policy_rate" )
VAR US = CALCULATE ( [Latest Value], dim_indicator[indicator_key] = "us_fed_funds_rate" )
RETURN EA - US
```

```dax
-- Nominal policy rate minus inflation. This is the measure that says whether
-- policy is actually restrictive: 3% with 5% inflation is expansionary.
Real Policy Rate =
VAR Nominal = CALCULATE ( [Latest Value], dim_indicator[category] = "Monetary policy" )
VAR Inflation = CALCULATE (
        [Latest Value],
        dim_indicator[category] = "Prices",
        dim_indicator[measure_type] = "rate"
    )
RETURN Nominal - Inflation
```

```dax
Inflation Gap vs Target =
VAR Inflation = CALCULATE (
        [Latest Value],
        dim_indicator[category] = "Prices",
        dim_indicator[measure_type] = "rate"
    )
VAR Target = SELECTEDVALUE ( dim_region[inflation_target_pct], 2 )
RETURN Inflation - Target
```

```dax
-- How far behind the data is. An operational measure rather than an economic
-- one, and one most dashboards hide: it is what tells the reader that the
-- inflation figure on screen describes a month that ended some time ago.
Publication Lag (days) =
VAR LastObs = MAX ( fct_observations[observation_date] )
RETURN DATEDIFF ( LastObs, TODAY (), DAY )
```

## Dashboard layout

Three pages, built on the divergence story.

**Overview** — KPI cards for each bloc's policy rate, inflation and the
EUR/USD rate, each with its publication lag; a line chart of the two policy
rates since 2015; the spread as a bar chart below it on the same axis.

**Monetary policy** — nominal and real rates side by side. The real-rate chart
is the one that carries the argument, because it shows the two central banks
reaching restrictive territory at different times.

**Prices and labour** — inflation against the 2% target line for both blocs,
and euro area unemployment. Use `measure_type = "rate"` as a filter so the raw
US CPI index cannot accidentally be plotted on the same axis.

With ten or more series a line chart becomes unreadable, so prefer a sorted
bar chart for comparisons at a point in time and keep lines for two or three
series at most.
