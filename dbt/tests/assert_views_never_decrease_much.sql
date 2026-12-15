{{ config(severity = 'warn') }}
-- YouTube occasionally removes spam views, so allow small drops; a big drop means bad data.
select *
from {{ ref('fct_video_daily_stats') }}
where views_gained < -0.05 * view_count
  and view_count > 1000
