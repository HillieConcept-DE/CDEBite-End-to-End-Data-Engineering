with model_counts as (
    select count(*) as model_rows, count(distinct order_id) as unique_orders
    from {{ ref('order_delivery_times') }}
),
source_counts as (
    select count(*) as source_rows
    from {{ source('cdebite_raw', 'raw_orders') }}
)
select *
from model_counts cross join source_counts
where model_rows <> source_rows or unique_orders <> model_rows
