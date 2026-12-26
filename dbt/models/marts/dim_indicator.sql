-- One row per indicator, including the ones computed in dbt.
--
-- measure_type is the field that matters most downstream: a 'rate' may be
-- compared across regions directly, an 'index' may not, and a 'ratio' is
-- bilateral and belongs to no single region.
select
    name          as indicator_key,
    label         as indicator_label,
    description,
    region        as region_key,
    category,
    unit,
    measure_type,
    geo_coverage,
    source        as source_system,
    frequency,
    cast(is_derived as boolean) as is_derived
from {{ ref('indicator_metadata') }}
