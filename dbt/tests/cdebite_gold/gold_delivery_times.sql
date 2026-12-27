{{ config(tags=['cdebite_gold'], severity='warn') }}
select order_id from {{ ref('fct_orders') }} where delivered=1 and (delivery_minutes is null or order_value_issue)
