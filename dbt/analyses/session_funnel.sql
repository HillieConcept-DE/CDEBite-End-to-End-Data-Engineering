-- Count sessions in sequence. Equal timestamps are allowed at source precision.
with events as (
    select user_id, session_id, event_name, event_timestamp
    from {{ ref('stg_app_events') }}
    where user_id is not null and session_id is not null and event_timestamp is not null
), opened as (
    select user_id, session_id, min(event_timestamp) as opened_at
    from events where event_name='app_opened' group by user_id, session_id
), viewed as (
    select o.user_id, o.session_id, min(e.event_timestamp) as viewed_at
    from opened o left join events e on o.user_id=e.user_id and o.session_id=e.session_id
        and e.event_name='restaurant_viewed' and e.event_timestamp>=o.opened_at
    group by o.user_id, o.session_id
), added as (
    select v.user_id, v.session_id, v.viewed_at, min(e.event_timestamp) as added_at
    from viewed v left join events e on v.user_id=e.user_id and v.session_id=e.session_id
        and e.event_name='item_added' and e.event_timestamp>=v.viewed_at
    group by v.user_id, v.session_id, v.viewed_at
), checkout as (
    select a.user_id, a.session_id, a.viewed_at, a.added_at, min(e.event_timestamp) as checkout_at
    from added a left join events e on a.user_id=e.user_id and a.session_id=e.session_id
        and e.event_name='checkout_started' and e.event_timestamp>=a.added_at
    group by a.user_id, a.session_id, a.viewed_at, a.added_at
), placed as (
    select c.user_id, c.session_id, c.viewed_at, c.added_at, c.checkout_at, min(e.event_timestamp) as placed_at
    from checkout c left join events e on c.user_id=e.user_id and c.session_id=e.session_id
        and e.event_name='order_placed' and e.event_timestamp>=c.checkout_at
    group by c.user_id, c.session_id, c.viewed_at, c.added_at, c.checkout_at
)
select count(*) as opened_sessions, count(viewed_at) as viewed_sessions, count(added_at) as added_sessions,
       count(checkout_at) as checkout_sessions, count(placed_at) as converted_sessions,
       count(checkout_at)-count(placed_at) as lost_after_checkout
from placed
