{{ config(materialized='view', tags=['cdebite_gold'], alias='mart_marketing_performance') }}

with campaigns as (
    select promo_code, count(*) as campaign_count,
           case when count(*)=1 then max(campaign_name) end as campaign_name,
           case when count(*)=1 then max(discount_type) end as discount_type
    from {{ ref('stg_marketing_campaigns_promos') }} where promo_code is not null group by promo_code
), usage_by_code as (
    select promo_code, count(*) as orders_placed, sum(delivered) as deliveries,
           count(distinct user_id) as customers, sum(delivered_value) as delivered_value,
           sum(case when delivered=1 then discount_amount else 0 end) as delivered_discounts
    from {{ ref('fct_orders') }} where promo_code is not null group by promo_code
)
select coalesce(c.promo_code,u.promo_code) as promo_code, c.campaign_name, c.discount_type,
       coalesce(c.campaign_count,0) as campaign_count, coalesce(u.orders_placed,0) as orders_placed,
       coalesce(u.deliveries,0) as deliveries, coalesce(u.customers,0) as customers,
       coalesce(u.delivered_value,0) as delivered_value, coalesce(u.delivered_discounts,0) as delivered_discounts
from campaigns c full outer join usage_by_code u on c.promo_code=u.promo_code
