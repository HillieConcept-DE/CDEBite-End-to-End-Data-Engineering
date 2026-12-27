{{ config(materialized='view', tags=['cdebite_silver'], alias='stg_payments') }}

with cleaned as (
    select
        nullif(trim(payment_id), '') as payment_id,
        nullif(trim(order_id), '') as order_id,
        lower(nullif(trim(payment_method), '')) as payment_method,
        lower(nullif(trim(payment_status), '')) as payment_status,
        amount,
        upper(nullif(trim(currency), '')) as currency,
        nullif(trim(provider_txn_ref), '') as provider_txn_ref,
        attempt_number,
        created_at,
        updated_at,
        loaded_at_utc,
        _rescued_data is not null as has_rescued_data
    from {{ source('cdebite_bronze', 'raw_payments') }}
),
ranked as (
    select *,
        row_number() over (partition by payment_id order by updated_at desc nulls last, loaded_at_utc desc nulls last) as version_rank,
        count(*) over (partition by payment_id) as source_versions
    from cleaned
)
select
    *,
    coalesce((attempt_number < 1 or amount < 0 or currency is null), false) as has_value_issue,
    false as has_parse_issue
from ranked
where version_rank = 1 or payment_id is null
