-- A day-on-day move of more than 5 percent in the reference exchange rate
-- has no precedent in the floating-rate era; it would mean a bad parse.
with ordered as (
    select
        observation_date,
        value,
        lag(value) over (order by observation_date) as previous_value
    from {{ ref('fct_observations') }}
    where indicator_key = 'eur_usd'
)

select observation_date, previous_value, value,
       100.0 * abs(value / previous_value - 1.0) as pct_change
from ordered
where previous_value is not null
  and abs(value / previous_value - 1.0) > 0.05
