{{ config(tags=['cdebite_silver']) }}
select distinct c.order_id
from {{ ref('stg_order_items') }} c
left join {{ ref('stg_orders') }} p on c.order_id = p.order_id
where c.order_id is not null and p.order_id is null
