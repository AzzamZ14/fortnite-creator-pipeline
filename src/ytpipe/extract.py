"""Daily public-data extraction: channels -> new uploads (incremental) -> stats snapshot of tracked videos."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from .config import Settings, load_channels
from .storage import RawStore, StateStore
from .youtube_client import QuotaExceeded, YouTubeClient

log = logging.getLogger(__name__)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_channel_ids(client: YouTubeClient, channels_cfg: list[dict], state: StateStore) -> list[dict]:
    """Turn config entries into [{channel_id, tier, is_own}], caching handle lookups in state."""
    cache = state.data.setdefault("handles", {})
    resolved = []
    for entry in channels_cfg:
        cid = entry.get("channel_id")
        handle = entry.get("handle")
        if not cid and handle:
            cid = cache.get(handle) or client.channel_id_for_handle(handle)
            if cid:
                cache[handle] = cid
            else:
                log.warning("Could not resolve handle %s", handle)
                continue
        if cid:
            resolved.append({"channel_id": cid, "handle": handle,
                             "tier": entry.get("tier", "unknown"), "is_own": bool(entry.get("is_own", False))})
    return resolved


def _slim_video(v: dict) -> dict:
    """Keep only the fields the warehouse uses (cuts stored size ~5x)."""
    sn = v.get("snippet", {})
    return {
        "id": v.get("id"),
        "snippet": {k: sn.get(k) for k in ("channelId", "title", "publishedAt", "liveBroadcastContent")},
        "contentDetails": {"duration": v.get("contentDetails", {}).get("duration")},
        "statistics": v.get("statistics", {}),
    }


def _slim_playlist_item(it: dict, channel_id: str) -> dict:
    return {"contentDetails": it.get("contentDetails", {}),
            "title": it.get("snippet", {}).get("title"), "_channel_id": channel_id}


def run_daily(client: YouTubeClient, settings: Settings, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    run_id = now.strftime("%Y%m%dT%H%M%SZ")
    raw = RawStore(settings.raw_dir)
    state = StateStore(settings.state_path)
    summary = {"run_id": run_id, "channels": 0, "new_videos": 0, "snapshotted": 0, "quota_hit": False}

    try:
        channels = resolve_channel_ids(client, load_channels(settings.channels_file), state)
        cfg_by_id = {c["channel_id"]: c for c in channels}
        # Stop tracking videos from channels that were removed from the config
        state.data["videos"] = {v: m for v, m in state.data["videos"].items() if m["channel_id"] in cfg_by_id}
        state.data["channels"] = {c: m for c, m in state.data["channels"].items() if c in cfg_by_id}

        # 1) Channel metadata + subscriber/view counts (also gives us each uploads playlist id)
        channel_items = list(client.channels(list(cfg_by_id)))
        for item in channel_items:  # attach our own labels so the warehouse can segment by tier
            item["_config"] = cfg_by_id.get(item["id"], {})
        raw.write("channels", channel_items, now, run_id)
        summary["channels"] = len(channel_items)

        # 2) Incremental uploads per channel
        backfill_cutoff = _iso(now - timedelta(days=settings.backfill_days))
        new_items = []
        for ch in channel_items:
            cid = ch["id"]
            uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
            hwm = state.data["channels"].get(cid, {}).get("last_published_at")
            stop_before = max(hwm, backfill_cutoff) if hwm else backfill_cutoff
            newest = hwm
            for it in client.playlist_items(uploads, stop_before=stop_before):
                vid = it["contentDetails"]["videoId"]
                published = it["contentDetails"].get("videoPublishedAt")
                if not published:  # private/deleted videos have no publish time
                    continue
                new_items.append(_slim_playlist_item(it, cid))
                state.data["videos"][vid] = {"channel_id": cid, "published_at": published}
                newest = max(newest or published, published)
            state.data["channels"][cid] = {"last_published_at": newest}
        raw.write("playlist_items", new_items, now, run_id)
        summary["new_videos"] = len(new_items)

        # 3) Drop videos past the tracking window, then snapshot the rest
        track_cutoff = _iso(now - timedelta(days=settings.track_days))
        state.data["videos"] = {v: m for v, m in state.data["videos"].items() if m["published_at"] >= track_cutoff}
        video_ids = sorted(state.data["videos"])
        stats = [_slim_video(v) for v in client.videos(video_ids)]
        raw.write("video_stats", stats, now, run_id)
        summary["snapshotted"] = len(stats)
    except QuotaExceeded as e:
        log.error("Stopping early: %s", e)
        summary["quota_hit"] = True
    finally:
        state.save()
        summary["quota_units"] = client.units_used

    log.info("Run summary: %s", summary)
    return summary
