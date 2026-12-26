"""Turn the indicator metadata in config.py into dbt seeds.

config.py stays the single source of truth; this script keeps the dimension
tables in step with it. Run it whenever an indicator is added or changed.
"""

import csv
from pathlib import Path

from monitor.config import DERIVED_SERIES, METADATA_FIELDS, REGIONS, SERIES

SEED_DIR = Path("dbt/seeds")


def write_csv(path, fieldnames, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    print(f"{path}: {len(rows)} rows")


def main():
    indicators = [
        {**item, "is_derived": item["source"] == "derived"}
        for item in (*SERIES, *DERIVED_SERIES)
    ]
    write_csv(
        SEED_DIR / "indicator_metadata.csv",
        [*METADATA_FIELDS, "is_derived"],
        indicators,
    )
    write_csv(
        SEED_DIR / "region_metadata.csv",
        ["region", "region_label", "currency", "central_bank", "inflation_target"],
        REGIONS,
    )


if __name__ == "__main__":
    main()
