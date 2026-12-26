-- Domain bounds, not statistical outlier detection: these catch a decimal
-- shift, a unit change at the source, or a column read from the wrong place.
with bounds as (
    select * from (values
        ('ecb_policy_rate',         -1.0,   20.0),
        ('us_fed_funds_rate',       -1.0,   25.0),
        ('hicp_euro_area',         -10.0,   50.0),
        ('us_cpi_yoy',             -10.0,   50.0),
        ('unemployment_euro_area',   0.0,   40.0),
        ('eur_usd',                  0.5,    2.0),
        ('us_cpi',                  50.0, 1000.0)
    ) as t(indicator_key, min_value, max_value)
)

select f.indicator_key, f.observation_date, f.value, b.min_value, b.max_value
from {{ ref('fct_observations') }} f
join bounds b using (indicator_key)
where f.value < b.min_value or f.value > b.max_value
