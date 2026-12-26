"""Which indicators to collect, from where, and what they mean.

This module is the single source of truth for the indicator dimension:
`scripts/export_metadata.py` turns the descriptive fields below into a dbt
seed, so a new indicator needs one entry here and nothing else.

Fields
------
name          stable key used everywhere downstream
label         short human-readable name for charts and dashboards
description   one line saying what the series actually measures
region        EA (euro area) or US
category      grouping for the dashboard
unit          unit of the stored value
measure_type  rate | index | ratio  -- decides how a value may be compared
geo_coverage  the exact aggregate the source publishes
source        which API module fetches it
frequency     native publication frequency
"""

SERIES = [
    {
        "name": "eur_usd",
        "label": "EUR/USD exchange rate",
        "description": "ECB daily euro reference exchange rate, US dollars per euro",
        "region": "EA",
        "category": "Exchange rate",
        "unit": "USD per EUR",
        "measure_type": "ratio",
        "geo_coverage": "EA (bilateral vs US)",
        "source": "ecb",
        "flow": "EXR",
        "key": "D.USD.EUR.SP00.A",
        "frequency": "daily",
    },
    {
        "name": "ecb_policy_rate",
        "label": "ECB policy rate",
        "description": "ECB main refinancing operations rate, the euro area policy rate",
        "region": "EA",
        "category": "Monetary policy",
        "unit": "percent per annum",
        "measure_type": "rate",
        "geo_coverage": "Euro area",
        "source": "ecb",
        "flow": "FM",
        "key": "D.U2.EUR.4F.KR.MRR_FR.LEV",
        "frequency": "daily",
    },
    {
        "name": "hicp_euro_area",
        "label": "Euro area inflation",
        "description": "Euro area HICP, annual rate of change in percent",
        "region": "EA",
        "category": "Prices",
        "unit": "percent, year on year",
        "measure_type": "rate",
        "geo_coverage": "EA20",
        "source": "eurostat",
        "dataset": "prc_hicp_manr",
        "filters": {"geo": "EA20", "coicop": "CP00", "unit": "RCH_A"},
        "frequency": "monthly",
    },
    {
        "name": "unemployment_euro_area",
        "label": "Euro area unemployment",
        "description": "Euro area unemployment rate, seasonally adjusted, percent of labour force",
        "region": "EA",
        "category": "Labour market",
        "unit": "percent of labour force",
        "measure_type": "rate",
        "geo_coverage": "EA21",
        "source": "eurostat",
        "dataset": "une_rt_m",
        "filters": {"geo": "EA21", "s_adj": "SA", "age": "TOTAL", "sex": "T", "unit": "PC_ACT"},
        "frequency": "monthly",
    },
    {
        "name": "us_cpi",
        "label": "US CPI (index)",
        "description": "US Consumer Price Index, all urban consumers, index 1982-84 = 100",
        "region": "US",
        "category": "Prices",
        "unit": "index, 1982-84 = 100",
        "measure_type": "index",
        "geo_coverage": "United States",
        "source": "fred",
        "series_id": "CPIAUCSL",
        "frequency": "monthly",
    },
    {
        "name": "us_fed_funds_rate",
        "label": "US federal funds rate",
        "description": "US effective federal funds rate, the US policy rate",
        "region": "US",
        "category": "Monetary policy",
        "unit": "percent per annum",
        "measure_type": "rate",
        "geo_coverage": "United States",
        "source": "fred",
        "series_id": "FEDFUNDS",
        "frequency": "monthly",
    },
]

# Indicators that do not come from an API but are computed downstream in dbt.
# They need an entry here so the indicator dimension is complete.
DERIVED_SERIES = [
    {
        "name": "us_cpi_yoy",
        "label": "US inflation",
        "description": "US CPI annual rate of change, computed from the index in dbt",
        "region": "US",
        "category": "Prices",
        "unit": "percent, year on year",
        "measure_type": "rate",
        "geo_coverage": "United States",
        "source": "derived",
        "frequency": "monthly",
    },
]

REGIONS = [
    {"region": "EA", "region_label": "Euro area", "currency": "EUR",
     "central_bank": "European Central Bank", "inflation_target": 2.0},
    {"region": "US", "region_label": "United States", "currency": "USD",
     "central_bank": "Federal Reserve", "inflation_target": 2.0},
]

METADATA_FIELDS = [
    "name", "label", "description", "region", "category",
    "unit", "measure_type", "geo_coverage", "source", "frequency",
]
