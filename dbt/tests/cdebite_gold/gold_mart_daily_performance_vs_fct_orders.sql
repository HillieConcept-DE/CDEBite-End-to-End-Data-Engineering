{{ config(tags=['cdebite_gold'], severity='error') }}
with a as (select sum(orders_placed) as actual from {{ ref('mart_daily_performance') }}),
b as (select count(*) as expected from {{ ref('fct_orders') }})
select * from a cross join b where actual is null or expected is null or actual <> expected
