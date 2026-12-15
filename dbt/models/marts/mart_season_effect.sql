-- Do videos posted right after a new season drops outperform? Buckets by days into the season.
select
    case
        when days_into_season is null then 'unknown season'
        when days_into_season <= 2  then '0-2 days (launch)'
        when days_into_season <= 7  then '3-7 days'
        when days_into_season <= 21 then '8-21 days'
        else '22+ days'
    end                                        as season_phase,
    is_short,
    count(*)                                   as n_videos,
    round(median(performance_index), 3)        as median_performance_index
from {{ ref('mart_video_performance') }}
where not is_own
group by 1, 2
