{{ config(tags=['cdebite_gold'], severity='error') }}
select count(distinct currency) as currencies from {{ ref('fct_payments') }}
having count(distinct currency) <> 1 or count(currency) <> count(*)
