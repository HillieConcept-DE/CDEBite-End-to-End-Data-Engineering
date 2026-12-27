{{ config(materialized='view', tags=['cdebite_gold'], alias='dim_restaurants') }}

with activity as (
    select restaurant_id, count(*) as order_count, sum(delivered) as deliveries,
           sum(cancelled) as cancellations, sum(delivered_value) as delivered_value,
           min(order_date) as first_order_date, max(order_date) as latest_order_date,
           round(avg(case when delivered=1 then delivery_minutes end),2) as avg_delivery_minutes
    from {{ ref('fct_orders') }} group by restaurant_id
)
select s.restaurant_id, s.restaurant_name, s.city, s.cuisine_type, s.is_active, coalesce(a.order_count,0) as order_count,
       coalesce(a.deliveries,0) as deliveries, coalesce(a.cancellations,0) as cancellations,
       coalesce(a.delivered_value,0) as delivered_value,
       a.first_order_date, a.latest_order_date, a.avg_delivery_minutes
from {{ ref('stg_restaurants') }} s left join activity a on s.restaurant_id=a.restaurant_id
