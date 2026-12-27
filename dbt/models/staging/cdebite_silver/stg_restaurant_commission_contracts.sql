{{ config(materialized='view', tags=['cdebite_silver'], alias='stg_restaurant_commission_contracts') }}

with cleaned as (
    select
        nullif(trim(contract_id), '') as contract_id,
        nullif(trim(restaurant_id), '') as restaurant_id,
        nullif(trim(restaurant_name), '') as restaurant_name,
        nullif(trim(commission_pct), '') as commission_pct_raw,
        try_cast(nullif(trim(commission_pct), '') as decimal(18,4)) as commission_pct,
        nullif(trim(onboarding_fee), '') as onboarding_fee_raw,
        try_cast(nullif(trim(onboarding_fee), '') as decimal(18,4)) as onboarding_fee,
        nullif(trim(effective_from), '') as effective_from_raw,
        try_cast(nullif(trim(effective_from), '') as date) as effective_from,
        nullif(trim(effective_to), '') as effective_to_raw,
        try_cast(nullif(trim(effective_to), '') as date) as effective_to,
        loaded_at_utc,
        _rescued_data is not null as has_rescued_data
    from {{ source('cdebite_bronze', 'raw_restaurant_commission_contracts') }}
),
ranked as (
    select *,
        row_number() over (partition by contract_id order by loaded_at_utc desc nulls last) as version_rank,
        count(*) over (partition by contract_id) as source_versions
    from cleaned
)
select
    *,
    coalesce((effective_from is null or effective_to < effective_from or commission_pct is null or commission_pct < 0), false) as has_value_issue,
    (commission_pct_raw is not null and commission_pct is null) or (onboarding_fee_raw is not null and onboarding_fee is null) or (effective_from_raw is not null and effective_from is null) or (effective_to_raw is not null and effective_to is null) as has_parse_issue
from ranked
where version_rank = 1 or contract_id is null
