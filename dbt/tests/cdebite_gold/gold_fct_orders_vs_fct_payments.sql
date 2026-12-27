{{ config(tags=['cdebite_gold'], severity='error') }}
with a as (select sum(succeeded_amount) as actual from {{ ref('fct_orders') }}),
b as (select sum(succeeded_amount) as expected from {{ ref('fct_payments') }})
select * from a cross join b where actual is null or expected is null or actual <> expected
