{{ config(materialized='view', tags=['cdebite_silver'], alias='stg_refunds') }}

with cleaned as (
    select
        nullif(trim(ticket_id), '') as ticket_id,
        order_id as original_order_id,

nullif(
    lower(
        trim(
            regexp_replace(trim(order_id), '^#', '')
        )
    ),
    ''
) as order_id,
        nullif(trim(reason), '') as reason,
        nullif(trim(refund_amount), '') as refund_amount_raw,
        try_cast(nullif(trim(refund_amount), '') as decimal(18,4)) as refund_amount,
        lower(nullif(trim(status), '')) as status,
        nullif(trim(created_at), '') as created_at_raw,
        try_cast(nullif(trim(created_at), '') as timestamp) as created_at,
        loaded_at_utc,
        _rescued_data is not null as has_rescued_data
    from {{ source('cdebite_bronze', 'raw_refunds') }}
),
ranked as (
    select *,
        row_number() over (partition by ticket_id order by loaded_at_utc desc nulls last) as version_rank,
        count(*) over (partition by ticket_id) as source_versions
    from cleaned
)
select
    *,
    coalesce((refund_amount is null or refund_amount < 0 or created_at is null), false) as has_value_issue,
    (refund_amount_raw is not null and refund_amount is null) or (created_at_raw is not null and created_at is null) as has_parse_issue
from ranked
where version_rank = 1 or ticket_id is null
