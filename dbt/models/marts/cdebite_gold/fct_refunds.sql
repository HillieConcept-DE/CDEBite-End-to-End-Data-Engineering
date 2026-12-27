{{ config(materialized='view', tags=['cdebite_gold'], alias='fct_refunds') }}

select ticket_id, order_id, reason, status, refund_amount, created_at,
       case when status = 'approved' then refund_amount else 0 end as approved_amount,
       case when status = 'pending' then refund_amount else 0 end as pending_amount
from {{ ref('stg_refunds') }}
