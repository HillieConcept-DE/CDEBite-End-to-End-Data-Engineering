{{ config(materialized='view', tags=['cdebite_silver'], alias='stg_app_events') }}

with cleaned as (
    select
        nullif(trim(event_id), '') as event_id,
        nullif(trim(session_id), '') as session_id,
        nullif(trim(user_id), '') as user_id,
        nullif(trim(order_id), '') as order_id,
        nullif(trim(restaurant_id), '') as restaurant_id,
        lower(nullif(trim(event_name), '')) as event_name,
        event_timestamp,
        ingested_at,
        upper(nullif(trim(promo_code), '')) as promo_code,
        lower(nullif(trim(device_platform), '')) as device_platform,
        nullif(trim(app_version), '') as app_version,
        lower(nullif(trim(city), '')) as city,
        nullif(trim(source_file), '') as source_file,
        _rescued_data is not null as has_rescued_data,
        loaded_at_utc
    from {{ source('cdebite_bronze', 'raw_app_events') }}
),
ranked as (
    select *,
        row_number() over (partition by event_id order by loaded_at_utc desc nulls last) as version_rank,
        count(*) over (partition by event_id) as source_versions
    from cleaned
)
select
    *,
    coalesce((event_timestamp is null or event_name is null), false) as has_value_issue,
    false as has_parse_issue
from ranked
where version_rank = 1 or event_id is null
