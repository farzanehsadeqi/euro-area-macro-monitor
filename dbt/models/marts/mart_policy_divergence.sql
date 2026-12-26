-- Monthly comparison of the two blocs: the table the dashboard is built on.
--
-- Frequency is harmonised to monthly because inflation and unemployment are
-- published monthly; the daily series are collapsed to a monthly mean. A mean
-- rather than an end-of-month value, so a single policy meeting late in the
-- month does not misrepresent the stance that prevailed through it.
with monthly as (

    select
        indicator_key,
        cast(date_trunc('month', observation_date) as date) as month_start,
        avg(value)   as value,
        count(*)     as observations_in_month
    from {{ ref('fct_observations') }}
    group by 1, 2

),

wide as (

    select
        month_start,
        max(case when indicator_key = 'ecb_policy_rate'        then value end) as ea_policy_rate,
        max(case when indicator_key = 'us_fed_funds_rate'      then value end) as us_policy_rate,
        max(case when indicator_key = 'hicp_euro_area'         then value end) as ea_inflation,
        max(case when indicator_key = 'us_cpi_yoy'             then value end) as us_inflation,
        max(case when indicator_key = 'unemployment_euro_area' then value end) as ea_unemployment,
        max(case when indicator_key = 'eur_usd'                then value end) as eur_usd
    from monthly
    group by 1

)

select
    month_start,
    ea_policy_rate,
    us_policy_rate,
    ea_policy_rate - us_policy_rate          as policy_rate_spread,

    ea_inflation,
    us_inflation,
    ea_inflation - us_inflation              as inflation_gap,
    ea_inflation - 2.0                       as ea_inflation_vs_target,
    us_inflation - 2.0                       as us_inflation_vs_target,

    -- Nominal rate minus inflation: says whether policy is actually
    -- restrictive. A 3% rate with 5% inflation is expansionary.
    ea_policy_rate - ea_inflation            as ea_real_rate,
    us_policy_rate - us_inflation            as us_real_rate,
    (ea_policy_rate - ea_inflation)
      - (us_policy_rate - us_inflation)      as real_rate_spread,

    ea_unemployment,
    eur_usd
from wide
order by month_start
