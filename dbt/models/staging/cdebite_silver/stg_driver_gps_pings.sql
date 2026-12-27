{{ config(materialized='view', tags=['cdebite_silver'], alias='stg_driver_gps_pings') }}

with cleaned as (
    select
        nullif(trim(ping_id), '') as ping_id,
        nullif(trim(courier_id), '') as courier_id,
        nullif(trim(order_id), '') as order_id,
        ping_timestamp,
        received_at,
        latitude,
        longitude,
        speed_kmh,
        heading_deg,
        accuracy_m,
        lower(nullif(trim(courier_status), '')) as courier_status,
        battery_pct,
        nullif(trim(source_file), '') as source_file,
        _rescued_data is not null as has_rescued_data,
        loaded_at_utc
    from {{ source('cdebite_bronze', 'raw_driver_gps_pings') }}
),
ranked as (
    select *,
        row_number() over (partition by ping_id order by loaded_at_utc desc nulls last) as version_rank,
        count(*) over (partition by ping_id) as source_versions
    from cleaned
)
select
    *,
    coalesce((latitude is null or longitude is null or speed_kmh < 0 or battery_pct not between 0 and 100 or latitude not between -90 and 90 or longitude not between -180 and 180), false) as has_value_issue,
    false as has_parse_issue
from ranked
where version_rank = 1 or ping_id is null
