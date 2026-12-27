{{ config(tags=['cdebite_gold'], severity='error') }}
select * from {{ ref('fct_refunds') }} where status is null or status not in ('approved', 'pending')
