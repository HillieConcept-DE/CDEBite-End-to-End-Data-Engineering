{{ config(tags=['cdebite_gold'], severity='warn') }}
select order_id from {{ ref('fct_orders') }} where delivered=1 and contract_matches <> 1
