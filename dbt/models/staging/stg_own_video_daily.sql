{{ config(enabled = var('own_channel')) }}

-- Analytics API re-pulls a trailing window every run; keep the latest pull per video/day.
select
    video_id, day, views, minutes_watched, avg_view_duration_s, avg_view_pct, likes, subscribers_gained
from (
    select
        payload ->> '$.video'                                       as video_id,
        cast(payload ->> '$.day' as date)                           as day,
        try_cast(payload ->> '$.views' as bigint)                   as views,
        try_cast(payload ->> '$.estimatedMinutesWatched' as double) as minutes_watched,
        try_cast(payload ->> '$.averageViewDuration' as double)     as avg_view_duration_s,
        try_cast(payload ->> '$.averageViewPercentage' as double)   as avg_view_pct,
        try_cast(payload ->> '$.likes' as bigint)                   as likes,
        try_cast(payload ->> '$.subscribersGained' as bigint)       as subscribers_gained,
        row_number() over (partition by payload ->> '$.video', payload ->> '$.day' order by _snapshot_ts desc) as rn
    from {{ read_raw('own_video_daily') }}
)
where rn = 1
