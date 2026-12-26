-- Daily series skip weekends and holidays, so a short gap is normal.
-- More than 10 calendar days means the pipeline missed a stretch.
with ordered as (
    select
        indicator_key,
        observation_date,
        lag(observation_date) over (
            partition by indicator_key order by observation_date
        ) as previous_date
    from {{ ref('fct_observations') }}
    where frequency = 'daily'
)

select indicator_key, previous_date, observation_date,
       date_diff('day', previous_date, observation_date) as gap_days
from ordered
where previous_date is not null
  and date_diff('day', previous_date, observation_date) > 10
