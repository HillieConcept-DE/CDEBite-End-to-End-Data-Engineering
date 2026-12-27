{{ config(tags=['cdebite_gold'], severity='error') }}
with a as (select count(*) as actual from {{ ref('fct_payments') }}),
b as (select count(*) as expected from {{ ref('stg_payments') }})
select * from a cross join b where actual is null or expected is null or actual <> expected
