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

## A worked example: the series that silently stopped

This is the failure the staleness test was written for, and it had already
happened by the time the test existed.

`hicp_euro_area` last returned a new observation on 7 October 2026. For two
and a half months the workflow ran every morning, every test passed, the
repository committed, the charts regenerated — and euro area inflation sat
frozen at its December 2025 value. Nothing in the pipeline was broken. The
API answered with HTTP 200 and a well-formed response every single day. It
simply had nothing new in it.

Diagnosis took three rounds, each ruling out a hypothesis:

1. **A retired geo code?** `scripts/check_sources.py` showed `EA20` was still
   accepted — but Eurostat labels it *"Euro area – 20 countries (2023-2025)"*.
   The fixed-composition aggregates are closed by construction: each one ends
   when the next member joins. Switching to `EA`, the changing-composition
   aggregate, extended the history back to 1997 and still stopped at
   December 2025.

2. **A retired dataset?** `prc_hicp_midx` and `prc_hicp_mmor` stopped at the
   same month, and so did the ECB's own `ICP` series — the ECB republishes
   Eurostat's figures, so it was never an independent fallback.

3. **A migrated classification.** Eurostat's catalogue settled it. The titles
   now read *"HICP - monthly data (annual rate of change) **(1997-2025)**"*:
   the whole `prc_hicp_*` family is closed, replaced by `prc_hicp_minr` under
   the ECOICOP version 2 classification.

Three things changed in the replacement, and any one of them would have made a
blind guess fail: the dimension is `coicop18` rather than `coicop`, all-items
is `TOTAL` rather than `CP00`, and a 2025=100 base was added.

Because the definition changed rather than merely extending, the incremental
loader would have appended the new series after the old one with an invisible
seam where the two conventions meet. `scripts/refetch_series.py` drops a
series and fetches its whole history again, which is the right tool whenever
a source definition changes.

**What to take from it.** A pipeline that keeps running while one series
quietly ages is worse than one that crashes, because nothing tells you. The
test that catches it compares each series' latest observation against its
expected publication lag, and that is the single most valuable test in this
project. Everything else guards against code that is wrong today; this one
guards against the world changing underneath code that was right yesterday.

**Still open.** Euro area inflation now comes from the changing-composition
`EA` aggregate while unemployment uses `EA21`, a fixed composition
back-calculated across history. Both are legitimate published conventions,
but they are not the same set of countries, and
`dim_indicator.geo_coverage` records which is which per series rather than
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
The scripts in `powerbi/queries/` do this with the import culture pinned to
`en-US`, and that matters more than it looks: these files write numbers with
a decimal point, and a machine whose locale reads the point as a thousands
separator loads 3.88 as 388 without any error. See `powerbi/README.md`.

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

Three pages. The division follows a constraint in the model rather than
taste: the measures read the star schema, which is related to `dim_date`,
while the charts read `mart_policy_divergence`, which is not. A slicer can
drive one or the other, never both, so no page mixes them. Each page's
slicer comes from the table its own visuals read.

**Overview** — where things stand now. Seven cards: each bloc's policy rate
and inflation, the two gaps between them, and EUR/USD. Then a table of every
series against its age in days.

That table began as a single card and had to become a table. The lag measure
takes a maximum, so one card reports the freshest series: in late December
2026 it read 1 day, while on the same screen unemployment was 87 days old
and every inflation figure 56. The card did the opposite of its job.

**Monetary policy** — nominal rates, then real rates below. The real-rate
chart carries the argument: both blocs went deeply negative through the
inflation shock (euro area -9.4% in October 2022, US -8.4% in March), but
the recovery parted, and over the two years to November 2026 the euro area
averaged -0.2% against the US +1.0%.

The `Real Rate Spread` card on that page will not equal the chart's last
point. The card pairs each series' latest reading, so a policy rate from
last week against inflation from last month; the chart pairs November with
November. Both are right; the subtitle says which is which.

**Prices and labour** — inflation for both blocs against a dashed line at 2,
and euro area unemployment. The series begin at different dates (euro area
inflation 1997, unemployment 2000, US inflation 2016, since the FRED pull
starts in 2015 and a year-on-year figure needs twelve months behind it), so
the slicer is left at roughly 2016 rather than full history.

With ten or more series a line chart becomes unreadable, so prefer a sorted
bar chart for comparisons at a point in time and keep lines for two or three
series at most.
