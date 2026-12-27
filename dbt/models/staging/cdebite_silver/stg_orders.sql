{{ config(materialized='view', tags=['cdebite_silver'], alias='stg_orders') }}

with cleaned as (
    select
        nullif(trim(order_id), '') as order_id,
        nullif(trim(user_id), '') as user_id,
        nullif(trim(restaurant_id), '') as restaurant_id,
        delivery_latitude,
        delivery_longitude,
        nullif(trim(courier_id), '') as courier_id,
        upper(nullif(trim(promo_code), '')) as promo_code,
        lower(nullif(trim(order_status), '')) as order_status,
        subtotal_amount,
        delivery_fee,
        discount_amount,
        total_amount,
        placed_at,
        preparing_at,
        picked_up_at,
        delivered_at,
        cancelled_at,
        updated_at,
        loaded_at_utc,
        _rescued_data is not null as has_rescued_data
    from {{ source('cdebite_bronze', 'raw_orders') }}
),
ranked as (
    select *,
        row_number() over (partition by order_id order by updated_at desc nulls last, loaded_at_utc desc nulls last) as version_rank,
        count(*) over (partition by order_id) as source_versions
    from cleaned
)
select
    *,
    coalesce((total_amount < 0 or picked_up_at < placed_at or delivered_at < picked_up_at or delivered_at < placed_at or preparing_at < placed_at or picked_up_at < preparing_at or cancelled_at < placed_at or delivery_latitude not between -90 and 90 or delivery_longitude not between -180 and 180), false) as has_value_issue,
    false as has_parse_issue,
    case when delivered_at >= placed_at then round((unix_micros(delivered_at) - unix_micros(placed_at)) / 60000000.0, 2) end as delivery_minutes,
    case when picked_up_at >= placed_at then round((unix_micros(picked_up_at) - unix_micros(placed_at)) / 60000000.0, 2) end as minutes_to_pickup,
    case when delivered_at >= picked_up_at then round((unix_micros(delivered_at) - unix_micros(picked_up_at)) / 60000000.0, 2) end as transit_minutes
from ranked
where version_rank = 1 or order_id is null
