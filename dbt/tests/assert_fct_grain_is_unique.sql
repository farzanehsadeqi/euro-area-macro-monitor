-- The declared grain of fct_observations: one row per indicator per date.
select indicator_key, observation_date, count(*) as n
from {{ ref('fct_observations') }}
group by 1, 2
having count(*) > 1
