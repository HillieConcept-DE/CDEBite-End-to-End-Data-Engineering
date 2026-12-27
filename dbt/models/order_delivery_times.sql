select
    order_id,
    restaurant_id,
    courier_id,
    order_status,
    placed_at,
    picked_up_at,
    delivered_at,
    timestampdiff(SECOND, placed_at, picked_up_at) / 60.0 as minutes_before_pickup,
    timestampdiff(SECOND, picked_up_at, delivered_at) / 60.0 as minutes_after_pickup,
    timestampdiff(SECOND, placed_at, delivered_at) / 60.0 as total_delivery_minutes
from {{ source('cdebite_raw', 'raw_orders') }}
