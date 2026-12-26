{{ config(severity = 'warn') }}

-- A series that silently stops updating is the failure mode this project is
-- most exposed to: the pipeline keeps running, the tests keep passing, and
-- the number on the dashboard quietly ages. Thresholds are generous enough
-- to allow normal publication lag.
--
-- Severity is 'warn', not 'error': a stale upstream source is not a reason
-- to fail the build and stop the rest of the data from updating.
with thresholds as (
    select * from (values
        ('daily',    10),
        ('monthly', 120)
    ) as t(frequency, max_stale_days)
),

latest as (
    select indicator_key, frequency, max(observation_date) as latest_observation
    from {{ ref('fct_observations') }}
    group by 1, 2
)

select
    l.indicator_key,
    l.frequency,
    l.latest_observation,
    date_diff('day', l.latest_observation, current_date) as days_stale,
    t.max_stale_days
from latest l
join thresholds t using (frequency)
where date_diff('day', l.latest_observation, current_date) > t.max_stale_days
