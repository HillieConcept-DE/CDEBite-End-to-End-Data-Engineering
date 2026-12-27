{{ config(materialized='view', tags=['cdebite_silver'], alias='stg_courier_shifts') }}

with cleaned as (
    select
        nullif(trim(shift_id), '') as shift_id,
        nullif(trim(courier_id), '') as courier_id,
        lower(nullif(trim(city), '')) as city,
        lower(nullif(trim(vehicle_type), '')) as vehicle_type,
        nullif(trim(shift_start_ts), '') as shift_start_ts_raw,
        try_cast(nullif(trim(shift_start_ts), '') as timestamp) as shift_start_ts,
        nullif(trim(shift_end_ts), '') as shift_end_ts_raw,
        try_cast(nullif(trim(shift_end_ts), '') as timestamp) as shift_end_ts,
        nullif(trim(base_hourly_rate), '') as base_hourly_rate_raw,
        try_cast(nullif(trim(base_hourly_rate), '') as decimal(18,4)) as base_hourly_rate,
        nullif(trim(peak_bonus_per_order), '') as peak_bonus_per_order_raw,
        try_cast(nullif(trim(peak_bonus_per_order), '') as decimal(18,4)) as peak_bonus_per_order,
        loaded_at_utc,
        _rescued_data is not null as has_rescued_data
    from {{ source('cdebite_bronze', 'raw_courier_shifts') }}
),
ranked as (
    select *,
        row_number() over (partition by shift_id order by loaded_at_utc desc nulls last) as version_rank,
        count(*) over (partition by shift_id) as source_versions
    from cleaned
)
select
    *,
    coalesce((shift_start_ts is null or shift_end_ts <= shift_start_ts or base_hourly_rate < 0), false) as has_value_issue,
    (shift_start_ts_raw is not null and shift_start_ts is null) or (shift_end_ts_raw is not null and shift_end_ts is null) or (base_hourly_rate_raw is not null and base_hourly_rate is null) or (peak_bonus_per_order_raw is not null and peak_bonus_per_order is null) as has_parse_issue
from ranked
where version_rank = 1 or shift_id is null
