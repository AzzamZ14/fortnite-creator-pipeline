-- One row per video per snapshot day (latest snapshot wins), with day-over-day deltas.
with daily as (
    select * exclude (rn)
    from (
        select *, row_number() over (partition by video_id, snapshot_date order by snapshot_ts desc) as rn
        from {{ ref('stg_video_stats') }}
    )
    where rn = 1
)

select
    video_id,
    channel_id,
    snapshot_date,
    snapshot_ts,
    hours_since_publish,
    view_count,
    like_count,
    comment_count,
    view_count - lag(view_count) over w                               as views_gained,
    like_count - lag(like_count) over w                               as likes_gained,
    date_diff('day', lag(snapshot_date) over w, snapshot_date)        as days_since_prev_snapshot
from daily
window w as (partition by video_id order by snapshot_date)
