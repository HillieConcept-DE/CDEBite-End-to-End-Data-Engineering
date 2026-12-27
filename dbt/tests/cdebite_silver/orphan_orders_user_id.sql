{{ config(tags=['cdebite_silver']) }}
select distinct c.user_id
from {{ ref('stg_orders') }} c
left join {{ ref('stg_users') }} p on c.user_id = p.user_id
where c.user_id is not null and p.user_id is null
