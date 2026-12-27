{{ config(materialized='view', tags=['cdebite_gold'], alias='mart_event_activity') }}

select event_name, count(*) as events, count(distinct session_id) as sessions,
       count(distinct user_id) as users_seen, count(distinct order_id) as linked_orders
from {{ ref('stg_app_events') }} group by event_name
