"""Rewrite raw JSONL in place, keeping only the fields the warehouse uses (for data saved before slimming existed)."""
import json
import sys
from pathlib import Path

from ytpipe.extract import _slim_playlist_item, _slim_video

root = Path(sys.argv[1])
for f in root.glob("video_stats/*/*.jsonl"):
    rows = [json.loads(l) for l in f.read_text().splitlines()]
    f.write_text("".join(json.dumps({**r, "payload": _slim_video(r["payload"])}) + "\n" for r in rows))
for f in root.glob("playlist_items/*/*.jsonl"):
    rows = [json.loads(l) for l in f.read_text().splitlines()]
    f.write_text("".join(json.dumps({**r, "payload": _slim_playlist_item(r["payload"], r["payload"].get("_channel_id"))}) + "\n" for r in rows))
print("slimmed", root)
