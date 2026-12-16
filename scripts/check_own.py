"""Sanity check: lifetime analytics for the signed-in channel (proves the sign-in is for the right channel)."""
from datetime import date

import requests

from ytpipe.config import Settings
from ytpipe.own_channel import REPORTS_URL, access_token

s = Settings()
sess = requests.Session()
tok = access_token(s, sess)
params = {"ids": "channel==MINE", "startDate": "2015-01-01", "endDate": date.today().isoformat(),
          "metrics": "views,estimatedMinutesWatched,averageViewPercentage,subscribersGained",
          "dimensions": "video", "sort": "-views", "maxResults": 50}
r = sess.get(REPORTS_URL, headers={"Authorization": f"Bearer {tok}"}, params=params, timeout=30)
print("status", r.status_code)
d = r.json()
if "error" in d:
    print(d["error"].get("message"))
else:
    rows = d.get("rows") or []
    print("videos with data:", len(rows), "| total views:", sum(x[1] for x in rows))
    for row in rows[:5]:
        print(row)
