-- One row per indicator and observation date.
--
-- The Python storage layer already keeps a single row per indicator-date,
-- so this is defensive rather than corrective: if that layer ever starts
-- retaining full revision history, this model keeps the marts on the
-- latest published figure without any other change downstream.
with ranked as (

    select
        *,
        row_number() over (
            partition by indicator_key, observation_date
            order by vintage_date desc
        ) as vintage_rank
    from {{ ref('stg_observations') }}

)

select
    indicator_key,
    observation_date,
    vintage_date,
    value,
    source_system,
    frequency
from ranked
where vintage_rank = 1
