-- Grain: one row per indicator per observation date.
--
-- vintage_date is an attribute, not part of the grain: the store keeps the
-- currently published figure and the date it was first seen, not the full
-- revision history. It still answers "was this number revised recently?".
with api_rows as (

    select * from {{ ref('int_observations') }}

),

derived_rows as (

    select * from {{ ref('int_us_cpi_yoy') }}

),

combined as (

    select * from api_rows
    union all
    select * from derived_rows

)

select
    c.indicator_key,
    i.region_key,
    c.observation_date,
    c.vintage_date,
    c.value,
    i.measure_type,
    i.category,
    c.frequency,
    date_diff('day', c.observation_date, c.vintage_date) as publication_lag_days
from combined c
left join {{ ref('dim_indicator') }} i
    on i.indicator_key = c.indicator_key
