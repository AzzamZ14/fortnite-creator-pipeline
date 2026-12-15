-- Normalizes each video against its own channel so a 10k-sub creator and a 5M-sub creator
-- are comparable: performance_index = views_7d / channel's median views_7d. 1.0 = typical, 2.0 = 2x normal.
with g as (
    select * from {{ ref('fct_video_growth') }} where views_7d is not null
),

channel_baseline as (
    select channel_id, median(views_7d) as channel_median_views_7d, count(*) as channel_videos_with_7d
    from g
    group by 1
)

select
    v.video_id,
    v.channel_id,
    c.channel_title,
    c.tier,
    c.is_own,
    v.title,
    v.published_at_local,
    v.publish_dow,
    v.publish_hour,
    v.duration_bucket,
    v.is_short,
    v.season_name,
    v.days_into_season,
    g.views_1d,
    g.views_7d,
    g.views_30d,
    b.channel_median_views_7d,
    round(g.views_7d / nullif(b.channel_median_views_7d, 0), 3)  as performance_index,
    round(g.views_1d / nullif(g.views_7d, 0), 3)                 as first_day_share   -- how front-loaded the views are
from g
join {{ ref('dim_video') }} v using (video_id)
join {{ ref('dim_channel') }} c on c.channel_id = v.channel_id
join channel_baseline b on b.channel_id = v.channel_id
where b.channel_videos_with_7d >= 3   -- need a few videos before a baseline means anything
