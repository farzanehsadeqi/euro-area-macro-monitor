-- Reads the Parquet store as-is. Renaming and casting only; no business logic.
with source as (

    select * from read_parquet('{{ var("parquet_path") }}')

)

select
    series_key                  as indicator_key,
    cast(date as date)          as observation_date,
    cast(vintage_date as date)  as vintage_date,
    cast(value as double)       as value,
    source                      as source_system,
    frequency
from source
