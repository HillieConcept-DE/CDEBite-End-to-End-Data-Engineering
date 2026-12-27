{{ config(severity='warn', tags=['cdebite_silver']) }}
select contract_id, has_parse_issue, has_value_issue, has_rescued_data, source_versions
from {{ ref('stg_restaurant_commission_contracts') }}
where has_parse_issue or has_value_issue or has_rescued_data or source_versions > 1
