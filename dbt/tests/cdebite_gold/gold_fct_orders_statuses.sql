{{ config(tags=['cdebite_gold'], severity='error') }}
select * from {{ ref('fct_orders') }} where order_status is null or order_status not in ('delivered', 'cancelled', 'placed', 'preparing', 'picked_up')
