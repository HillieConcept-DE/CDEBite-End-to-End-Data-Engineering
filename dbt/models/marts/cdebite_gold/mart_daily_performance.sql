{{ config(materialized='view', tags=['cdebite_gold'], alias='mart_daily_performance') }}

select order_date, count(*) as orders_placed, count(distinct user_id) as customers,
       sum(delivered) as deliveries, sum(cancelled) as cancellations,
       count(*)-sum(delivered)-sum(cancelled) as in_progress,
       round(100.0*sum(delivered)/count(*),2) as delivery_pct,
       round(100.0*sum(cancelled)/count(*),2) as cancellation_pct,
       sum(delivered_value) as delivered_value,
       round(sum(delivered_value)/nullif(sum(delivered),0),2) as avg_delivered_order_value,
       sum(payment_attempts) as payment_attempts,
       round(100.0*sum(successful_attempts)/nullif(sum(payment_attempts),0),2) as payment_success_pct,
       sum(refund_tickets) as refund_tickets, sum(approved_refunds) as approved_refunds
from {{ ref('fct_orders') }} group by order_date
