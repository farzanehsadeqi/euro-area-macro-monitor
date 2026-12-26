-- An observation dated in the future means a parsing or timezone error.
select indicator_key, observation_date
from {{ ref('fct_observations') }}
where observation_date > current_date
