-- Latest known state of each channel
select * exclude (rn)
from (
    select *, row_number() over (partition by channel_id order by snapshot_ts desc) as rn
    from {{ ref('stg_channels') }}
)
where rn = 1
