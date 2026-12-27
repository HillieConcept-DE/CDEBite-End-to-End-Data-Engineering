{{ config(tags=['cdebite_gold'], severity='warn') }}
select order_id from {{ ref('fct_orders') }} where successful_attempts > 1
