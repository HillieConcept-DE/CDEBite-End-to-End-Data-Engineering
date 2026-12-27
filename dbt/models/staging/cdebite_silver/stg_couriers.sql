{{ config(materialized='view', tags=['cdebite_silver'], alias='stg_couriers') }}

with cleaned as (
    select
        nullif(trim(courier_id), '') as courier_id,
        lower(nullif(trim(city), '')) as city,
        lower(nullif(trim(vehicle_type), '')) as vehicle_type,
        created_at,
        loaded_at_utc,
        _rescued_data is not null as has_rescued_data
    from {{ source('cdebite_bronze', 'raw_couriers') }}
),
ranked as (
    select *,
        row_number() over (partition by courier_id order by loaded_at_utc desc nulls last) as version_rank,
        count(*) over (partition by courier_id) as source_versions
    from cleaned
)
select
    *,
    coalesce((false), false) as has_value_issue,
    false as has_parse_issue
from ranked
where version_rank = 1 or courier_id is null
