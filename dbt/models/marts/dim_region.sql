select
    region          as region_key,
    region_label,
    currency,
    central_bank,
    cast(inflation_target as double) as inflation_target_pct
from {{ ref('region_metadata') }}
