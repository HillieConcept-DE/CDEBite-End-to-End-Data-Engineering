{{ config(tags=['cdebite_gold'], severity='error') }}
with a as (select sum(approved_refunds) as actual from {{ ref('mart_financial_performance') }}),
b as (select sum(approved_refunds) as expected from {{ ref('fct_orders') }})
select * from a cross join b where actual is null or expected is null or actual <> expected
