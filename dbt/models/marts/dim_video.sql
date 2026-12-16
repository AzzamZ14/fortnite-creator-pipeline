with latest as (
    select * exclude (rn)
    from (
        select *, row_number() over (partition by video_id order by snapshot_ts desc) as rn
        from {{ ref('stg_video_stats') }}
        where channel_id in (select channel_id from {{ ref('dim_channel') }})
    )
    where rn = 1
),

seasons as (
    select season_name, cast(start_date as date) as start_date, cast(end_date as date) as end_date
    from {{ ref('fortnite_seasons') }}
)

select
    v.video_id,
    v.channel_id,
    v.title,
    v.published_at,
    timezone('{{ var("report_tz") }}', v.published_at)                as published_at_local,
    dayname(timezone('{{ var("report_tz") }}', v.published_at))       as publish_dow,
    hour(timezone('{{ var("report_tz") }}', v.published_at))          as publish_hour,
    v.duration_seconds,
    case
        when v.duration_seconds <= 180 then 'short'      -- Shorts can be up to 3 min
        when v.duration_seconds < 600  then '3-10 min'
        when v.duration_seconds < 1200 then '10-20 min'
        else '20+ min'
    end                                                              as duration_bucket,
    v.duration_seconds <= 180                                        as is_short,
    v.live_broadcast_content,
    s.season_name,
    date_diff('day', s.start_date, cast(v.published_at as date))     as days_into_season
from latest v
left join seasons s
    on cast(v.published_at as date) between s.start_date and coalesce(s.end_date, date '2999-12-31')
