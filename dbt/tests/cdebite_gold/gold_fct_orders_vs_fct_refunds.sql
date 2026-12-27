{{ config(tags=['cdebite_gold'], severity='error') }}
with a as (select sum(approved_refunds) as actual from {{ ref('fct_orders') }}),
b as (select sum(approved_amount) as expected from {{ ref('fct_refunds') }})
select * from a cross join b where actual is null or expected is null or actual <> expected
