"""One-time discovery: find active English-language Fortnite channels and tier them by subscribers.

Uses search.list (100 quota units per call) ONCE to seed config/channels.yaml - the daily pipeline never searches.
"""
from collections import Counter
from datetime import datetime, timedelta, timezone

import yaml

from ytpipe.config import Settings
from ytpipe.youtube_client import YouTubeClient

QUERIES = ["fortnite", "fortnite chapter 7", "fortnite tips", "fortnite funny moments",
           "fortnite zero build", "fortnite challenge", "fortnite news update"]
PER_TIER = 12
TIERS = [("small", 1_000, 10_000), ("mid", 10_000, 500_000), ("large", 500_000, 10**10)]

s = Settings()
client = YouTubeClient(s.api_key, quota_budget=2500)
since = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")

seen = Counter()
for q in QUERIES:
    page = None
    for _ in range(2):
        params = {"part": "snippet", "q": q, "type": "video", "maxResults": 50, "publishedAfter": since,
                  "relevanceLanguage": "en", "regionCode": "US", "order": "relevance"}
        if page:
            params["pageToken"] = page
        data = client._get("search", params, cost=100)
        for it in data.get("items", []):
            seen[it["snippet"]["channelId"]] += 1
        page = data.get("nextPageToken")
        if not page:
            break

stats = {c["id"]: c for c in client.channels(list(seen))}
cfg_path = s.channels_file
cfg = yaml.safe_load(cfg_path.read_text())
own = [c for c in cfg["channels"] if c.get("is_own")]
own_ids = {c.get("channel_id") for c in own}

picked = []
for tier, lo, hi in TIERS:
    cands = []
    for cid, ch in stats.items():
        st = ch.get("statistics", {})
        if cid in own_ids or st.get("hiddenSubscriberCount"):
            continue
        subs, vids = int(st.get("subscriberCount", 0)), int(st.get("videoCount", 0))
        if lo <= subs < hi and vids >= 20:
            cands.append((seen[cid], subs, cid, ch["snippet"]["title"]))
    cands.sort(reverse=True)
    for hits, subs, cid, title in cands[:PER_TIER]:
        picked.append({"channel_id": cid, "tier": tier, "name": title})
        print(f"{tier:5}  {subs:>10,} subs  {title}")

cfg["channels"] = own + picked
cfg_path.write_text("# Seeded by scripts/discover_channels.py; edit freely.\n" + yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True))
print(f"\nSaved {len(picked)} channels (+ your own). Quota used: {client.units_used}")
