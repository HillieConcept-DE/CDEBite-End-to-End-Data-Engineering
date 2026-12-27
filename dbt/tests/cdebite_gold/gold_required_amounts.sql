{{ config(tags=['cdebite_gold'], severity='error') }}
select order_id from {{ ref('fct_orders') }} where delivered=1 and (subtotal_amount is null or total_amount is null or delivery_fee is null)
union all select order_id from {{ ref('fct_refunds') }} where refund_amount is null or refund_amount < 0
union all select order_id from {{ ref('fct_payments') }} where amount is null or amount < 0
