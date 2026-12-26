"""Probe every configured series and report what the API actually returns.

Run this when a series stops updating. For Eurostat it also lists the geo
codes the dataset currently accepts, which is what catches an aggregate
being retired -- EA20 giving way to EA21, for instance.

    python scripts/check_sources.py
"""

import requests

from monitor.config import SERIES
from monitor.pipeline import fetch_one

EUROSTAT_BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"


def available_geo_codes(dataset, filters):
    """Ask a Eurostat dataset which geo codes it currently publishes."""
    params = {"format": "JSON", "lang": "EN", "lastTimePeriod": 1}
    params.update({k: v for k, v in filters.items() if k != "geo"})
    try:
        payload = requests.get(f"{EUROSTAT_BASE}/{dataset}", params=params, timeout=30).json()
        labels = payload["dimension"]["geo"]["category"]["label"]
        return {k: v for k, v in labels.items() if k.startswith(("EA", "EU"))}
    except Exception as exc:
        return {"error": str(exc)}


def main():
    for item in SERIES:
        name = item["name"]
        try:
            df = fetch_one(item)
            if df.empty:
                print(f"{name}: EMPTY -- the API answered but returned no rows")
            else:
                print(f"{name}: {len(df)} rows, latest {df['date'].max().date()} = {df['value'].iloc[-1]}")
        except Exception as exc:
            print(f"{name}: FAILED -- {exc}")

        if item["source"] == "eurostat":
            codes = available_geo_codes(item["dataset"], item["filters"])
            current = item["filters"].get("geo")
            status = "present" if current in codes else "NOT PUBLISHED ANY MORE"
            print(f"    configured geo={current} -> {status}")
            print(f"    aggregates available: {codes}")


if __name__ == "__main__":
    main()
