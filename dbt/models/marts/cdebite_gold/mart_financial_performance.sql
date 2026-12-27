{{ config(materialized='view', tags=['cdebite_gold'], alias='mart_financial_performance') }}

with priced as (
    select *, case when delivered=1 and contract_matches=1
                  and commission_raw between 0 and {{ var('commission_divisor', 0) }}
                  and {{ var('commission_divisor', 0) }} in (1,100)
              then round(subtotal_amount*commission_raw/nullif({{ var('commission_divisor', 0) }},0),2)
              end as estimated_commission
    from {{ ref('fct_orders') }}
)
select order_date, sum(delivered_value) as delivered_value,
       sum(case when delivered=1 then delivery_fee else 0 end) as delivered_fees,
       sum(succeeded_amount) as successful_payment_amount,
       sum(approved_refunds) as approved_refunds, sum(pending_refunds) as pending_refunds,
       sum(succeeded_amount)-sum(approved_refunds) as successful_less_approved,
       sum(delivered)-count(estimated_commission) as unpriced_deliveries,
       case when sum(delivered)=count(estimated_commission) then sum(estimated_commission) end as estimated_commission
from priced group by order_date
