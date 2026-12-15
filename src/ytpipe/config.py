from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Settings:
    api_key: str = field(default_factory=lambda: os.getenv("YOUTUBE_API_KEY", ""))
    raw_dir: Path = field(default_factory=lambda: Path(os.getenv("RAW_DIR", ROOT / "data" / "raw")))
    state_path: Path = field(default_factory=lambda: Path(os.getenv("STATE_PATH", ROOT / "state" / "state.json")))
    channels_file: Path = field(default_factory=lambda: Path(os.getenv("CHANNELS_FILE", ROOT / "config" / "channels.yaml")))
    track_days: int = int(os.getenv("TRACK_DAYS", "90"))          # keep snapshotting a video this many days after upload
    backfill_days: int = int(os.getenv("BACKFILL_DAYS", "90"))    # how far back to pull uploads for a new channel
    quota_budget: int = int(os.getenv("QUOTA_BUDGET", "9000"))
    # Own-channel (YouTube Analytics API, OAuth)
    oauth_client_id: str = field(default_factory=lambda: os.getenv("YT_OAUTH_CLIENT_ID", ""))
    oauth_client_secret: str = field(default_factory=lambda: os.getenv("YT_OAUTH_CLIENT_SECRET", ""))
    oauth_refresh_token: str = field(default_factory=lambda: os.getenv("YT_OAUTH_REFRESH_TOKEN", ""))


def load_channels(path: Path) -> list[dict]:
    """channels.yaml -> list of {handle?, channel_id?, tier?, is_own?}"""
    cfg = yaml.safe_load(Path(path).read_text()) or {}
    return cfg.get("channels", [])
