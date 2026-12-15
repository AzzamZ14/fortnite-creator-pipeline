-- Views at fixed ages (1d / 7d / 30d) using the first snapshot taken after each mark.
-- A 36h tolerance absorbs daily-schedule jitter; if we missed the window the value stays null
-- rather than being silently overstated.
select
    video_id,
    channel_id,
    arg_min(view_count, hours_since_publish) filter (where hours_since_publish between 24  and 24  + 36) as views_1d,
    arg_min(view_count, hours_since_publish) filter (where hours_since_publish between 168 and 168 + 36) as views_7d,
    arg_min(view_count, hours_since_publish) filter (where hours_since_publish between 720 and 720 + 36) as views_30d,
    max(view_count)                    as views_latest,
    max(hours_since_publish)           as max_age_hours,
    count(*)                           as n_snapshots
from {{ ref('fct_video_daily_stats') }}
group by 1, 2
