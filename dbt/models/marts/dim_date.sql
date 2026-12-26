-- A continuous daily calendar spanning the data, which Power BI needs for
-- time intelligence: without one, year-on-year measures break on any gap.
with bounds as (

    select
        min(observation_date) as first_date,
        max(observation_date) as last_date
    from {{ ref('fct_observations') }}

),

calendar as (

    select unnest(generate_series(
        (select first_date from bounds),
        (select last_date from bounds),
        interval 1 day
    )) as date_key

)

select
    cast(date_key as date)                    as date_key,
    year(date_key)                            as year,
    quarter(date_key)                         as quarter,
    month(date_key)                           as month,
    monthname(date_key)                       as month_name,
    strftime(date_key, '%Y-%m')               as year_month,
    cast(date_trunc('month', date_key) as date)   as month_start,
    cast(date_trunc('quarter', date_key) as date) as quarter_start,
    dayofweek(date_key)                       as day_of_week,
    dayofweek(date_key) between 1 and 5       as is_weekday
from calendar
