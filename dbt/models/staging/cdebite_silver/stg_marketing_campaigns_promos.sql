{{ config(materialized='view', tags=['cdebite_silver'], alias='stg_marketing_campaigns_promos') }}

with cleaned as (
    select
        nullif(trim(campaign_promo_id), '') as campaign_promo_id,
        nullif(trim(campaign_name), '') as campaign_name,
        upper(nullif(trim(promo_code), '')) as promo_code,
        lower(nullif(trim(discount_type), '')) as discount_type,
        nullif(trim(discount_value), '') as discount_value_raw,
        try_cast(nullif(trim(discount_value), '') as decimal(18,4)) as discount_value,
        nullif(trim(min_order_subtotal), '') as min_order_subtotal_raw,
        try_cast(nullif(trim(min_order_subtotal), '') as decimal(18,4)) as min_order_subtotal,
        nullif(trim(start_date), '') as start_date_raw,
        try_cast(nullif(trim(start_date), '') as date) as start_date,
        nullif(trim(end_date), '') as end_date_raw,
        try_cast(nullif(trim(end_date), '') as date) as end_date,
        lower(nullif(trim(target_city), '')) as target_city,
        loaded_at_utc,
        _rescued_data is not null as has_rescued_data
    from {{ source('cdebite_bronze', 'raw_marketing_campaigns_promos') }}
),
ranked as (
    select *,
        row_number() over (partition by campaign_promo_id order by loaded_at_utc desc nulls last) as version_rank,
        count(*) over (partition by campaign_promo_id) as source_versions
    from cleaned
)
select
    *,
    coalesce((end_date < start_date or discount_value < 0), false) as has_value_issue,
    (discount_value_raw is not null and discount_value is null) or (min_order_subtotal_raw is not null and min_order_subtotal is null) or (start_date_raw is not null and start_date is null) or (end_date_raw is not null and end_date is null) as has_parse_issue
from ranked
where version_rank = 1 or campaign_promo_id is null
