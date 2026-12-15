"""Raw landing zone: append-only JSONL files partitioned by entity and snapshot date.

Layout:  data/raw/<entity>/dt=YYYY-MM-DD/<run_id>.jsonl
Every record is wrapped with ingestion metadata so the warehouse can dedupe.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


class RawStore:
    def __init__(self, root: str | Path):
        self.root = Path(root)

    def write(self, entity: str, records: Iterable[dict], snapshot_ts: datetime, run_id: str) -> Path | None:
        records = list(records)
        if not records:
            return None
        part = self.root / entity / f"dt={snapshot_ts:%Y-%m-%d}"
        part.mkdir(parents=True, exist_ok=True)
        path = part / f"{run_id}.jsonl"
        ts = snapshot_ts.astimezone(timezone.utc).isoformat()
        with path.open("w", encoding="utf-8") as f:
            for rec in records:
                f.write(json.dumps({"_snapshot_ts": ts, "_run_id": run_id, "payload": rec}) + "\n")
        return path


class StateStore:
    """Tiny JSON state file: high-water marks per channel + the set of videos we track."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.data = {"channels": {}, "videos": {}}
        if self.path.exists():
            self.data = json.loads(self.path.read_text())
            self.data.setdefault("channels", {})
            self.data.setdefault("videos", {})

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2, sort_keys=True))
        tmp.replace(self.path)
