"""Drop one series from the store and fetch its whole history again.

Needed when a series definition changes rather than just extending: the
incremental loader resumes from the last stored date, so it would leave the
old definition's history in place and append the new one after it, with an
invisible seam where the two meet.

    python scripts/refetch_series.py hicp_euro_area
"""

import sys

import pandas as pd

from monitor import storage
from monitor.config import SERIES
from monitor.pipeline import fetch_one


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python scripts/refetch_series.py <series_name>")

    name = sys.argv[1]
    item = next((s for s in SERIES if s["name"] == name), None)
    if item is None:
        raise SystemExit(f"'{name}' is not in config.SERIES")

    existing = storage.load_existing()
    before = existing[existing["series_key"] == name]
    print(f"stored now: {len(before)} rows", end="")
    if not before.empty:
        print(f", {before['date'].min().date()} to {before['date'].max().date()}")
    else:
        print()

    fresh = fetch_one(item)
    print(f"fetched:    {len(fresh)} rows, "
          f"{fresh['date'].min().date()} to {fresh['date'].max().date()}")

    if fresh.empty:
        raise SystemExit("Refusing to drop the old rows: the fetch returned nothing.")

    kept = existing[existing["series_key"] != name]
    combined = pd.concat([kept, fresh], ignore_index=True)
    combined = combined.sort_values(["series_key", "date"]).reset_index(drop=True)
    combined.to_parquet(storage.PARQUET_PATH, index=False)

    print(f"store now:  {len(combined):,} rows total")


if __name__ == "__main__":
    main()
