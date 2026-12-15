"""Thin YouTube Data API v3 client with quota tracking and retries.

Quota costs (units): channels.list=1, playlistItems.list=1, videos.list=1.
We deliberately never call search.list (100 units).
"""
from __future__ import annotations

import time
from typing import Any, Iterator

import requests

BASE_URL = "https://www.googleapis.com/youtube/v3"
DAILY_QUOTA = 10_000


class QuotaExceeded(RuntimeError):
    pass


class YouTubeClient:
    def __init__(self, api_key: str, quota_budget: int = 9_000, session: requests.Session | None = None):
        if not api_key:
            raise ValueError("YOUTUBE_API_KEY is not set")
        self.api_key = api_key
        self.quota_budget = quota_budget
        self.units_used = 0
        self.session = session or requests.Session()

    # ---- low level -------------------------------------------------------
    def _get(self, resource: str, params: dict[str, Any], cost: int = 1) -> dict:
        if self.units_used + cost > self.quota_budget:
            raise QuotaExceeded(f"Quota budget {self.quota_budget} reached ({self.units_used} used)")
        params = {**params, "key": self.api_key}
        for attempt in range(5):
            resp = self.session.get(f"{BASE_URL}/{resource}", params=params, timeout=30)
            if resp.status_code == 200:
                self.units_used += cost
                return resp.json()
            if resp.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            if resp.status_code == 403 and "quotaExceeded" in resp.text:
                raise QuotaExceeded(resp.text)
            resp.raise_for_status()
        resp.raise_for_status()
        return {}

    # ---- endpoints -------------------------------------------------------
    def channel_id_for_handle(self, handle: str) -> str | None:
        data = self._get("channels", {"part": "id", "forHandle": handle.lstrip("@")})
        items = data.get("items", [])
        return items[0]["id"] if items else None

    def channels(self, channel_ids: list[str]) -> Iterator[dict]:
        for batch in _chunks(channel_ids, 50):
            data = self._get("channels", {
                "part": "snippet,statistics,contentDetails",
                "id": ",".join(batch),
                "maxResults": 50,
            })
            yield from data.get("items", [])

    def playlist_items(self, playlist_id: str, stop_before: str | None = None) -> Iterator[dict]:
        """Yield uploads newest-first; stop once we reach videos published at/before `stop_before`."""
        page_token = None
        while True:
            params = {"part": "contentDetails,snippet", "playlistId": playlist_id, "maxResults": 50}
            if page_token:
                params["pageToken"] = page_token
            data = self._get("playlistItems", params)
            for item in data.get("items", []):
                published = item["contentDetails"].get("videoPublishedAt")
                if stop_before and published and published <= stop_before:
                    return
                yield item
            page_token = data.get("nextPageToken")
            if not page_token:
                return

    def videos(self, video_ids: list[str]) -> Iterator[dict]:
        for batch in _chunks(video_ids, 50):
            data = self._get("videos", {
                "part": "snippet,statistics,contentDetails",
                "id": ",".join(batch),
                "maxResults": 50,
            })
            yield from data.get("items", [])


def _chunks(items: list, n: int) -> Iterator[list]:
    for i in range(0, len(items), n):
        yield items[i:i + n]
