{{ config(materialized='view', tags=['cdebite_gold'], alias='fct_payments') }}

select payment_id, order_id, payment_method, payment_status, amount, currency,
       attempt_number, created_at, updated_at,
       attempt_number > 1 as is_retry,
       case when payment_status = 'succeeded' then amount else 0 end as succeeded_amount
from {{ ref('stg_payments') }}
