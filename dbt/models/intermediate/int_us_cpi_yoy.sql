-- US CPI is published as an index level; the euro area series is already an
-- annual rate. This converts the index so the two blocs can be compared.
--
-- Joining on a 12-month date offset rather than lag(12) means a missing
-- month produces no row, instead of a silently wrong 11- or 13-month change.
with cpi as (

    select observation_date, value
    from {{ ref('int_observations') }}
    where indicator_key = 'us_cpi'

)

select
    'us_cpi_yoy'                                as indicator_key,
    current.observation_date                    as observation_date,
    current.vintage_date                        as vintage_date,
    100.0 * (current.value / prior.value - 1.0) as value,
    'derived'                                   as source_system,
    'monthly'                                   as frequency
from (
    select o.observation_date, o.value, o.vintage_date
    from {{ ref('int_observations') }} o
    where o.indicator_key = 'us_cpi'
) as current
join cpi as prior
  on prior.observation_date = current.observation_date - interval 1 year
