{{ config(enabled = var('own_channel')) }}

-- Your channel: private retention metrics joined to the same public dimensions,
-- plus how each video ranks against your own baseline.
with own as (
    select
        video_id,
        sum(views)                                              as views,
        sum(minutes_watched)                                    as minutes_watched,
        sum(avg_view_duration_s * views) / nullif(sum(views), 0) as avg_view_duration_s,
        sum(avg_view_pct * views) / nullif(sum(views), 0)        as avg_view_pct,
        sum(subscribers_gained)                                 as subscribers_gained
    from {{ ref('stg_own_video_daily') }}
    group by 1
)

select
    v.video_id,
    v.title,
    v.published_at_local,
    v.publish_dow,
    v.publish_hour,
    v.duration_bucket,
    v.season_name,
    o.views,
    round(o.minutes_watched, 1)        as minutes_watched,
    round(o.avg_view_duration_s, 1)    as avg_view_duration_s,
    round(o.avg_view_pct, 1)           as avg_view_pct,
    o.subscribers_gained,
    p.performance_index
from own o
join {{ ref('dim_video') }} v using (video_id)
left join {{ ref('mart_video_performance') }} p using (video_id)
