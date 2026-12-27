{{ config(materialized='view', tags=['cdebite_silver'], alias='stg_order_items') }}

with cleaned as (
    select
        nullif(trim(order_item_id), '') as order_item_id,
        nullif(trim(order_id), '') as order_id,
        nullif(trim(item_name), '') as item_name,
        nullif(trim(item_category), '') as item_category,
        quantity,
        unit_price,
        line_total,
        created_at,
        loaded_at_utc,
        _rescued_data is not null as has_rescued_data
    from {{ source('cdebite_bronze', 'raw_order_items') }}
),
ranked as (
    select *,
        row_number() over (partition by order_item_id order by loaded_at_utc desc nulls last) as version_rank,
        count(*) over (partition by order_item_id) as source_versions
    from cleaned
)
select
    *,
    coalesce((quantity is null or quantity <= 0 or unit_price < 0 or abs(line_total - quantity * unit_price) > 0.01), false) as has_value_issue,
    false as has_parse_issue
from ranked
where version_rank = 1 or order_item_id is null
