{{ config(tags=['cdebite_silver']) }}
select distinct c.restaurant_id
from {{ ref('stg_restaurant_commission_contracts') }} c
left join {{ ref('stg_restaurants') }} p on c.restaurant_id = p.restaurant_id
where c.restaurant_id is not null and p.restaurant_id is null
