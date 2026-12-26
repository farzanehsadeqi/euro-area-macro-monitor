"""Export the dbt marts to CSV for Power BI.

Power BI reads these from the repository's raw GitHub URLs, so the dashboard
refreshes from whatever the daily workflow last committed. CSV rather than
Parquet because Power BI's web connector handles it without a gateway.

Run after `dbt run`.
"""

from pathlib import Path

import duckdb

WAREHOUSE = Path("data/warehouse.duckdb")
OUT_DIR = Path("data/bi")

# Explicit sort keys matter: these files are rewritten and committed daily,
# and an unstable row order would make git treat the whole file as changed
# instead of storing a few appended lines.
TABLES = {
    "fct_observations": "indicator_key, observation_date",
    "dim_indicator": "indicator_key",
    "dim_region": "region_key",
    "dim_date": "date_key",
    "mart_policy_divergence": "month_start",
}


def main():
    if not WAREHOUSE.exists():
        raise SystemExit(
            f"{WAREHOUSE} not found. Run the dbt build first:\n"
            "    cd dbt && dbt seed --profiles-dir . && dbt run --profiles-dir ."
        )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(WAREHOUSE), read_only=True)

    for table, order_by in TABLES.items():
        target = OUT_DIR / f"{table}.csv"
        con.execute(
            f"copy (select * from {table} order by {order_by}) "
            f"to '{target}' (header, delimiter ',')"
        )
        rows = con.execute(f"select count(*) from {table}").fetchone()[0]
        size_kb = target.stat().st_size / 1024
        print(f"{target}: {rows:,} rows, {size_kb:.0f} KB")

    con.close()


if __name__ == "__main__":
    main()
