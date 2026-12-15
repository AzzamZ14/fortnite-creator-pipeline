with src as (
    select
        payload ->> '$.id'                                         as video_id,
        payload ->> '$.snippet.channelId'                          as channel_id,
        payload ->> '$.snippet.title'                              as title,
        try_cast(payload ->> '$.snippet.publishedAt' as timestamptz) as published_at,
        payload ->> '$.snippet.liveBroadcastContent'               as live_broadcast_content,
        payload ->> '$.contentDetails.duration'                    as duration_iso,
        try_cast(payload ->> '$.statistics.viewCount' as bigint)    as view_count,
        try_cast(payload ->> '$.statistics.likeCount' as bigint)    as like_count,      -- null if hidden
        try_cast(payload ->> '$.statistics.commentCount' as bigint) as comment_count,   -- null if disabled
        _snapshot_ts                                               as snapshot_ts
    from {{ read_raw('video_stats') }}
)

select
    *,
    {{ iso_duration_seconds('duration_iso') }}                    as duration_seconds,
    cast(snapshot_ts as date)                                     as snapshot_date,
    date_diff('minute', published_at, snapshot_ts) / 60.0         as hours_since_publish
from src
where video_id is not null
