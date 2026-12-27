{{ config(materialized='view', tags=['cdebite_gold'], alias='mart_delivery_performance') }}

select city, count(*) as deliveries, count(delivery_minutes) as timed_deliveries,
       round(avg(delivery_minutes),2) as avg_delivery_minutes,
       round(avg(minutes_to_pickup),2) as avg_minutes_to_pickup,
       round(avg(transit_minutes),2) as avg_transit_minutes,
       sum(case when delivery_minutes > 45 then 1 else 0 end) as over_45_minutes,
       round(100.0*sum(case when delivery_minutes > 45 then 1 else 0 end)
             /nullif(count(delivery_minutes),0),2) as over_45_pct
from {{ ref('fct_orders') }} where delivered=1 group by city
