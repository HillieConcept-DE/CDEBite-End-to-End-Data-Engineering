{{ config(materialized='view', tags=['cdebite_gold'], alias='fct_orders') }}

with payments as (
    select order_id, count(*) as attempts,
           sum(case when payment_status='succeeded' then 1 else 0 end) as successes,
           sum(succeeded_amount) as paid
    from {{ ref('fct_payments') }} group by order_id
), refunds as (
    select order_id, count(*) as tickets, sum(approved_amount) as approved,
           sum(pending_amount) as pending
    from {{ ref('fct_refunds') }} group by order_id
), items as (
    select order_id, sum(quantity) as item_units, sum(line_total) as items_total
    from {{ ref('stg_order_items') }} group by order_id
), contracts as (
    select o.order_id, count(*) as matches,
           case when count(*)=1 then max(c.commission_pct) end as commission_raw
    from {{ ref('stg_orders') }} o join {{ ref('stg_restaurant_commission_contracts') }} c
      on o.restaurant_id=c.restaurant_id
     and cast(o.placed_at as date) >= c.effective_from
     and (c.effective_to is null or cast(o.placed_at as date) <= c.effective_to)
     and not c.has_parse_issue
    group by o.order_id
)
select o.order_id, o.user_id, o.restaurant_id, o.courier_id,
       coalesce(s.city,'unknown') as city, o.promo_code, o.order_status,
       o.placed_at, cast(o.placed_at as date) as order_date, o.delivered_at,
       o.subtotal_amount, o.delivery_fee, o.discount_amount, o.total_amount,
       i.item_units, i.items_total, o.delivery_minutes, o.minutes_to_pickup, o.transit_minutes,
       o.has_value_issue as order_value_issue,
       case when o.order_status='delivered' then 1 else 0 end as delivered,
       case when o.order_status='cancelled' then 1 else 0 end as cancelled,
       case when o.order_status='delivered' then o.total_amount else 0 end as delivered_value,
       coalesce(p.attempts,0) as payment_attempts, coalesce(p.successes,0) as successful_attempts,
       coalesce(p.paid,0) as succeeded_amount, coalesce(r.tickets,0) as refund_tickets,
       coalesce(r.approved,0) as approved_refunds, coalesce(r.pending,0) as pending_refunds,
       coalesce(c.matches,0) as contract_matches, c.commission_raw
from {{ ref('stg_orders') }} o
left join {{ ref('stg_restaurants') }} s on s.restaurant_id=o.restaurant_id
left join payments p on p.order_id=o.order_id
left join refunds r on r.order_id=o.order_id
left join items i on i.order_id=o.order_id
left join contracts c on c.order_id=o.order_id
