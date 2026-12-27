{{ config(tags=['cdebite_gold'], severity='warn') }}
select courier_id from {{ ref('dim_couriers') }} where unpriced_shifts > 0
