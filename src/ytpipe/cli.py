"""Command line entry point.

    python -m ytpipe.cli daily        # public channels: metadata, new uploads, stats snapshot
    python -m ytpipe.cli own          # your channel's private analytics (needs OAuth env vars)
    python -m ytpipe.cli resolve      # just resolve @handles -> channel IDs and print them
"""
from __future__ import annotations

import argparse
import json
import logging
import sys

from .config import Settings, load_channels
from .extract import resolve_channel_ids, run_daily
from .own_channel import run_own_channel
from .storage import StateStore
from .youtube_client import YouTubeClient


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    p = argparse.ArgumentParser(prog="ytpipe")
    p.add_argument("command", choices=["daily", "own", "resolve"])
    args = p.parse_args(argv)
    s = Settings()

    if args.command == "own":
        print(json.dumps(run_own_channel(s)))
        return 0

    client = YouTubeClient(s.api_key, quota_budget=s.quota_budget)
    if args.command == "resolve":
        state = StateStore(s.state_path)
        out = resolve_channel_ids(client, load_channels(s.channels_file), state)
        state.save()
        print(json.dumps(out, indent=2))
    else:
        summary = run_daily(client, s)
        print(json.dumps(summary))
        if summary["quota_hit"]:
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
