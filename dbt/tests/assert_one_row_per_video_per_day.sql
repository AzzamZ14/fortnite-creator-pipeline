select video_id, snapshot_date, count(*) as n
from {{ ref('fct_video_daily_stats') }}
group by 1, 2
having count(*) > 1
