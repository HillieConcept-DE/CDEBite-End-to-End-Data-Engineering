-- First observed delivered use per user and code. A user may enter several cohorts.
-- Exclude cohorts with less than 7 days of follow-up in this extract.
with delivered as (
    select user_id, promo_code, placed_at from {{ ref('fct_orders') }}
    where delivered=1 and user_id is not null
), cohorts as (
    select user_id, promo_code, min(placed_at) as first_use
    from delivered where promo_code is not null group by user_id, promo_code
), repeats as (
    select c.user_id, c.promo_code, count(d.placed_at) as repeat_orders
    from cohorts c left join delivered d on c.user_id=d.user_id
        and d.placed_at>c.first_use and d.placed_at<=c.first_use+interval 7 days
    where c.first_use+interval 7 days <= (select max(placed_at) from delivered)
    group by c.user_id, c.promo_code
)
select promo_code, count(*) as eligible_users, count_if(repeat_orders>0) as repeat_users,
       round(100.0*count_if(repeat_orders>0)/count(*),2) as repeat_pct
from repeats group by promo_code order by eligible_users desc
