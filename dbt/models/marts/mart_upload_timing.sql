-- When should you upload? Median performance index by day-of-week x hour, split by format.
select
    publish_dow,
    publish_hour,
    is_short,
    count(*)                                   as n_videos,
    count(distinct channel_id)                 as n_channels,
    round(median(performance_index), 3)        as median_performance_index,
    round(avg(performance_index), 3)           as avg_performance_index
from {{ ref('mart_video_performance') }}
where not is_own
group by 1, 2, 3
having count(*) >= {{ var('min_videos_per_slot') }}
