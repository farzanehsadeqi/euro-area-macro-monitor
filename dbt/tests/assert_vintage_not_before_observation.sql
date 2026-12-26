-- A figure cannot be published before the period it describes.
-- Monthly series are dated to the first of the month they cover, so the
-- vintage is always later; a violation points at a date-parsing bug.
select indicator_key, observation_date, vintage_date
from {{ ref('fct_observations') }}
where vintage_date < observation_date
