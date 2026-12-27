-- Placement to pickup includes both restaurant and courier wait.
-- Compare components on the same delivered orders with nonnegative durations.
select f.city, r.cuisine_type, hour(from_utc_timestamp(f.placed_at,'Europe/Lisbon')) as local_hour,
       count(*) as deliveries, percentile_approx(f.minutes_to_pickup,0.5) as median_to_pickup,
       percentile_approx(f.transit_minutes,0.5) as median_transit,
       percentile_approx(f.delivery_minutes,0.9) as p90_delivery
from {{ ref('fct_orders') }} f
left join {{ ref('stg_restaurants') }} r on f.restaurant_id=r.restaurant_id
where f.delivered=1 and f.minutes_to_pickup>=0 and f.transit_minutes>=0
group by 1,2,3 order by deliveries desc
