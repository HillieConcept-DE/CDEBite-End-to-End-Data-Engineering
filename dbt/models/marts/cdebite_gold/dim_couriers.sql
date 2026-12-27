{{ config(materialized='view', tags=['cdebite_gold'], alias='dim_couriers') }}

with activity as (
    select courier_id, count(*) as order_count, sum(delivered) as deliveries,
           sum(cancelled) as cancellations, sum(delivered_value) as delivered_value,
           min(order_date) as first_order_date, max(order_date) as latest_order_date,
           round(avg(case when delivered=1 then delivery_minutes end),2) as avg_delivery_minutes
    from {{ ref('fct_orders') }} group by courier_id
)
select s.courier_id, s.city, s.vehicle_type, coalesce(a.order_count,0) as order_count,
       coalesce(a.deliveries,0) as deliveries, coalesce(a.cancellations,0) as cancellations,
       coalesce(a.delivered_value,0) as delivered_value,
       a.first_order_date, a.latest_order_date, a.avg_delivery_minutes, h.shift_count, h.shift_hours, h.estimated_base_pay, h.unpriced_shifts
from {{ ref('stg_couriers') }} s left join activity a on s.courier_id=a.courier_id
left join (
    select courier_id, count(*) as shift_count, sum(hours_worked) as shift_hours,
           round(sum(hours_worked * base_hourly_rate),2) as estimated_base_pay,
           count(*) - count(hours_worked * base_hourly_rate) as unpriced_shifts
    from (
        select courier_id, case when base_hourly_rate >= 0 then base_hourly_rate end as base_hourly_rate,
               case when shift_end_ts > shift_start_ts then
                   (unix_micros(shift_end_ts)-unix_micros(shift_start_ts))/3600000000.0 end as hours_worked
        from {{ ref('stg_courier_shifts') }}
    ) shifts group by courier_id
) h on s.courier_id=h.courier_id
