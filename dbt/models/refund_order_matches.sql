with refunds as (
    select
        ticket_id,
        order_id as original_order_id,
        lower(trim(regexp_replace(trim(order_id), '^#', ''))) as clean_order_id
    from {{ source('cdebite_raw', 'raw_refunds') }}
),

orders as (
    select order_id
    from {{ source('cdebite_raw', 'raw_orders') }}
)

select
    refunds.ticket_id,
    refunds.original_order_id,
    refunds.clean_order_id,
    orders.order_id as matched_order_id,
    orders.order_id is not null as has_order_match
from refunds
left join orders
    on refunds.clean_order_id = orders.order_id
