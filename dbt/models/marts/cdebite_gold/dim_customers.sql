{{ config(materialized='view', tags=['cdebite_gold'], alias='dim_customers') }}

with activity as (
    select user_id, count(*) as order_count, sum(delivered) as deliveries,
           sum(cancelled) as cancellations, sum(delivered_value) as delivered_value,
           min(order_date) as first_order_date, max(order_date) as latest_order_date,
           round(avg(case when delivered=1 then delivery_minutes end),2) as avg_delivery_minutes
    from {{ ref('fct_orders') }} group by user_id
)
select s.user_id, s.city, s.signup_at, s.account_status, coalesce(a.order_count,0) as order_count,
       coalesce(a.deliveries,0) as deliveries, coalesce(a.cancellations,0) as cancellations,
       coalesce(a.delivered_value,0) as delivered_value,
       a.first_order_date, a.latest_order_date, a.avg_delivery_minutes, case when coalesce(a.deliveries,0)=0 then 'no deliveries'
            when a.deliveries=1 then 'one delivery' else 'repeat' end as customer_segment
from {{ ref('stg_users') }} s left join activity a on s.user_id=a.user_id
