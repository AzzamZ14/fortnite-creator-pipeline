import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from ytpipe.config import Settings
from ytpipe.extract import run_daily
from ytpipe.youtube_client import QuotaExceeded, YouTubeClient

NOW = datetime(2026, 12, 10, 11, 0, tzinfo=timezone.utc)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class FakeSession:
    """Mimics requests.Session.get against an in-memory YouTube."""

    def __init__(self, uploads):
        self.uploads = uploads  # channel_id -> list of (video_id, published_at) newest first
        self.calls = []

    def get(self, url, params, timeout):
        resource = url.rsplit("/", 1)[-1]
        self.calls.append(resource)
        if resource == "channels" and "forHandle" in params:
            body = {"items": [{"id": "UC_" + params["forHandle"]}]}
        elif resource == "channels":
            body = {"items": [
                {"id": cid, "snippet": {"title": cid}, "statistics": {"subscriberCount": "100"},
                 "contentDetails": {"relatedPlaylists": {"uploads": "UU" + cid}}}
                for cid in params["id"].split(",") if cid in self.uploads]}
        elif resource == "playlistItems":
            cid = params["playlistId"][2:]
            vids = self.uploads[cid]
            start = int(params.get("pageToken", 0))
            page = vids[start:start + 2]  # tiny pages to exercise pagination
            body = {"items": [{"contentDetails": {"videoId": v, "videoPublishedAt": p}, "snippet": {}} for v, p in page]}
            if start + 2 < len(vids):
                body["nextPageToken"] = str(start + 2)
        elif resource == "videos":
            body = {"items": [{"id": v, "statistics": {"viewCount": "10"}} for v in params["id"].split(",")]}
        else:
            raise AssertionError(resource)
        return FakeResp(body)


class FakeResp:
    status_code = 200

    def __init__(self, body):
        self._body = body
        self.text = json.dumps(body)

    def json(self):
        return self._body


@pytest.fixture
def settings(tmp_path: Path):
    cfg = tmp_path / "channels.yaml"
    cfg.write_text("channels:\n  - handle: '@alpha'\n    tier: mid\n  - channel_id: UC_beta\n    tier: small\n")
    return Settings(api_key="k", raw_dir=tmp_path / "raw", state_path=tmp_path / "state.json",
                    channels_file=cfg, track_days=30, backfill_days=30)


def read_entity(settings, entity):
    rows = []
    for f in sorted((settings.raw_dir / entity).glob("*/*.jsonl")):
        rows += [json.loads(line) for line in f.read_text().splitlines()]
    return rows


def test_first_run_backfills_only_within_window(settings):
    uploads = {
        "UC_alpha": [("a3", iso(NOW - timedelta(days=1))), ("a2", iso(NOW - timedelta(days=10))),
                     ("a1", iso(NOW - timedelta(days=45)))],   # a1 is older than backfill window
        "UC_beta": [("b1", iso(NOW - timedelta(days=3)))],
    }
    client = YouTubeClient("k", session=FakeSession(uploads))
    summary = run_daily(client, settings, now=NOW)

    assert summary["channels"] == 2
    assert summary["new_videos"] == 3
    assert {r["payload"]["id"] for r in read_entity(settings, "video_stats")} == {"a3", "a2", "b1"}
    state = json.loads(settings.state_path.read_text())
    assert state["channels"]["UC_alpha"]["last_published_at"] == uploads["UC_alpha"][0][1]
    assert state["handles"]["@alpha"] == "UC_alpha"
    # channel records carry our config labels for the warehouse
    tiers = {r["payload"]["id"]: r["payload"]["_config"]["tier"] for r in read_entity(settings, "channels")}
    assert tiers == {"UC_alpha": "mid", "UC_beta": "small"}


def test_second_run_is_incremental_and_never_uses_search(settings):
    uploads = {"UC_alpha": [("a1", iso(NOW - timedelta(days=2)))], "UC_beta": []}
    session = FakeSession(uploads)
    run_daily(YouTubeClient("k", session=session), settings, now=NOW)

    later = NOW + timedelta(days=1)
    uploads["UC_alpha"].insert(0, ("a2", iso(later - timedelta(hours=3))))
    summary = run_daily(YouTubeClient("k", session=session), settings, now=later)

    assert summary["new_videos"] == 1                     # only a2 is new
    assert summary["snapshotted"] == 2                    # but both are re-snapshotted
    assert "search" not in session.calls
    assert session.calls.count("channels") >= 2


def test_old_videos_age_out_of_tracking(settings):
    uploads = {"UC_alpha": [("a1", iso(NOW - timedelta(days=5)))], "UC_beta": []}
    session = FakeSession(uploads)
    run_daily(YouTubeClient("k", session=session), settings, now=NOW)
    summary = run_daily(YouTubeClient("k", session=session), settings, now=NOW + timedelta(days=40))
    assert summary["snapshotted"] == 0


def test_quota_budget_stops_cleanly_and_saves_state(settings):
    uploads = {"UC_alpha": [("a1", iso(NOW - timedelta(days=1)))], "UC_beta": []}
    client = YouTubeClient("k", quota_budget=1, session=FakeSession(uploads))  # handle lookup uses the only unit
    summary = run_daily(client, settings, now=NOW)
    assert summary["quota_hit"] is True
    assert settings.state_path.exists()


def test_client_refuses_to_exceed_budget():
    client = YouTubeClient("k", quota_budget=0, session=FakeSession({}))
    with pytest.raises(QuotaExceeded):
        client.channel_id_for_handle("@x")


def test_removed_channels_stop_being_tracked(settings):
    uploads = {"UC_alpha": [("a1", iso(NOW - timedelta(days=1)))], "UC_beta": [("b1", iso(NOW - timedelta(days=1)))]}
    session = FakeSession(uploads)
    run_daily(YouTubeClient("k", session=session), settings, now=NOW)
    settings.channels_file.write_text("channels:\n  - handle: '@alpha'\n    tier: mid\n")   # beta removed
    summary = run_daily(YouTubeClient("k", session=session), settings, now=NOW + timedelta(days=1))
    assert summary["snapshotted"] == 1
    state = json.loads(settings.state_path.read_text())
    assert set(state["videos"]) == {"a1"} and "UC_beta" not in state["channels"]
