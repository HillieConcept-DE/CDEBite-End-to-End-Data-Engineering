{{ config(tags=['cdebite_gold'], severity='error') }}
select * from {{ ref('fct_payments') }} where payment_status is null or payment_status not in ('succeeded', 'failed')
