{{ config(materialized='view', tags=['cdebite_silver'], alias='stg_users') }}

with cleaned as (
    select
        nullif(trim(user_id), '') as user_id,
        lower(nullif(trim(city), '')) as city,
        signup_at,
        lower(nullif(trim(account_status), '')) as account_status,
        updated_at,
        loaded_at_utc,
        _rescued_data is not null as has_rescued_data
    from {{ source('cdebite_bronze', 'raw_users') }}
),
ranked as (
    select *,
        row_number() over (partition by user_id order by updated_at desc nulls last, loaded_at_utc desc nulls last) as version_rank,
        count(*) over (partition by user_id) as source_versions
    from cleaned
)
select
    *,
    coalesce((false), false) as has_value_issue,
    false as has_parse_issue
from ranked
where version_rank = 1 or user_id is null
