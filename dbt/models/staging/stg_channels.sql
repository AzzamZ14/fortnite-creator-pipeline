select
    payload ->> '$.id'                                        as channel_id,
    payload ->> '$.snippet.title'                             as channel_title,
    payload ->> '$.snippet.customUrl'                         as custom_url,
    try_cast(payload ->> '$.snippet.publishedAt' as timestamptz) as channel_created_at,
    try_cast(payload ->> '$.statistics.subscriberCount' as bigint) as subscriber_count,  -- null if hidden
    try_cast(payload ->> '$.statistics.viewCount' as bigint)  as total_view_count,
    try_cast(payload ->> '$.statistics.videoCount' as bigint) as total_video_count,
    coalesce(payload ->> '$._config.tier', 'unknown')         as tier,
    coalesce(try_cast(payload ->> '$._config.is_own' as boolean), false) as is_own,
    _snapshot_ts                                              as snapshot_ts,
    cast(_snapshot_ts as date)                                as snapshot_date
from {{ read_raw('channels') }}
