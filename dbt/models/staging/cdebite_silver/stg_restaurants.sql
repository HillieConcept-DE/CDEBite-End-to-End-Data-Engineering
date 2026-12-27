{{ config(materialized='view', tags=['cdebite_silver'], alias='stg_restaurants') }}

with cleaned as (
    select
        nullif(trim(restaurant_id), '') as restaurant_id,
        nullif(trim(restaurant_name), '') as restaurant_name,
        lower(nullif(trim(cuisine_type), '')) as cuisine_type,
        lower(nullif(trim(city), '')) as city,
        latitude,
        longitude,
        avg_prep_time_mins,
        is_active,
        created_at,
        updated_at,
        loaded_at_utc,
        _rescued_data is not null as has_rescued_data
    from {{ source('cdebite_bronze', 'raw_restaurants') }}
),
ranked as (
    select *,
        row_number() over (partition by restaurant_id order by updated_at desc nulls last, loaded_at_utc desc nulls last) as version_rank,
        count(*) over (partition by restaurant_id) as source_versions
    from cleaned
)
select
    *,
    coalesce((avg_prep_time_mins < 0 or latitude not between -90 and 90 or longitude not between -180 and 180), false) as has_value_issue,
    false as has_parse_issue
from ranked
where version_rank = 1 or restaurant_id is null
