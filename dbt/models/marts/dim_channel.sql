-- Latest known state of each channel that is still tracked
-- (a channel removed from config/channels.yaml drops out after the next run).
with latest_run as (
    select max(snapshot_ts) as ts from {{ ref('stg_channels') }}
),
current_channels as (
    select distinct channel_id from {{ ref('stg_channels') }}, latest_run where snapshot_ts = latest_run.ts
)

select * exclude (rn)
from (
    select *, row_number() over (partition by channel_id order by snapshot_ts desc) as rn
    from {{ ref('stg_channels') }}
    where channel_id in (select channel_id from current_channels)
)
where rn = 1
