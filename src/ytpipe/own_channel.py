"""Private metrics for YOUR channel via the YouTube Analytics API (OAuth).

Pulls a per-video, per-day "top videos" report for a trailing window. Analytics data lags
2-3 days, so we re-pull the last `window_days` every run and dedupe in the warehouse.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone

import requests

from .config import Settings
from .storage import RawStore

log = logging.getLogger(__name__)

TOKEN_URL = "https://oauth2.googleapis.com/token"
REPORTS_URL = "https://youtubeanalytics.googleapis.com/v2/reports"
METRICS = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,subscribersGained"


def access_token(settings: Settings, session: requests.Session) -> str:
    resp = session.post(TOKEN_URL, data={
        "client_id": settings.oauth_client_id,
        "client_secret": settings.oauth_client_secret,
        "refresh_token": settings.oauth_refresh_token,
        "grant_type": "refresh_token",
    }, timeout=30)
    resp.raise_for_status()
    return resp.json()["access_token"]


def daily_video_report(day: date, token: str, session: requests.Session) -> list[dict]:
    resp = session.get(REPORTS_URL, headers={"Authorization": f"Bearer {token}"}, params={
        "ids": "channel==MINE",
        "startDate": day.isoformat(),
        "endDate": day.isoformat(),
        "metrics": METRICS,
        "dimensions": "video",
        "sort": "-views",
        "maxResults": 200,
    }, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    cols = [h["name"] for h in data.get("columnHeaders", [])]
    return [{**dict(zip(cols, row)), "day": day.isoformat()} for row in data.get("rows", []) or []]


def run_own_channel(settings: Settings, now: datetime | None = None, window_days: int = 7, lag_days: int = 2,
                    session: requests.Session | None = None) -> dict:
    if not (settings.oauth_client_id and settings.oauth_refresh_token):
        log.info("Own-channel OAuth not configured; skipping")
        return {"skipped": True}
    now = now or datetime.now(timezone.utc)
    session = session or requests.Session()
    token = access_token(settings, session)
    end = now.date() - timedelta(days=lag_days)
    rows = []
    for i in range(window_days):
        rows.extend(daily_video_report(end - timedelta(days=i), token, session))
    RawStore(settings.raw_dir).write("own_video_daily", rows, now, now.strftime("%Y%m%dT%H%M%SZ"))
    return {"rows": len(rows)}
