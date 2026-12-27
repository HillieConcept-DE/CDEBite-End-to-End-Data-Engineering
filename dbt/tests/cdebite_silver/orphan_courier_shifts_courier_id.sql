{{ config(tags=['cdebite_silver']) }}
select distinct c.courier_id
from {{ ref('stg_courier_shifts') }} c
left join {{ ref('stg_couriers') }} p on c.courier_id = p.courier_id
where c.courier_id is not null and p.courier_id is null
