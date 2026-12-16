# Fortnite Creator Analytics Pipeline

An ELT pipeline that tracks ~100-200 Fortnite YouTube channels every day, builds a time series of every
video's growth, and answers questions like:

- **When should I upload?** Performance by day-of-week × hour, normalized per channel
- **Do videos posted right after a new season drops do better?**
- **Shorts vs. long-form:** how front-loaded are views (day-1 share of week-1 views)?
- **My channel:** retention and watch time (private Analytics API) next to the public benchmark

## Architecture

```mermaid
flowchart LR
    A[YouTube Data API v3<br/>public channels] --> C[Python extractors<br/>incremental + quota-aware]
    B[YouTube Analytics API<br/>own channel, OAuth] --> C
    C --> D[(Raw landing zone<br/>JSONL, partitioned by date<br/>local or GCS)]
    D --> E[dbt + DuckDB<br/>staging -> dims/facts -> marts]
    S[seed: Fortnite seasons] --> E
    E --> F[Power BI / SQL]
    G[GitHub Actions cron<br/>or Airflow DAG] -.schedules.-> C
    G -.-> E
```

**Data model**

| Layer | Model | Grain |
|---|---|---|
| staging | `stg_channels`, `stg_video_stats`, `stg_own_video_daily` | one row per API record per snapshot |
| dims | `dim_channel`, `dim_video` (publish hour/day in Central time, duration bucket, season) | one row per channel / video |
| facts | `fct_video_daily_stats` | video × day, with day-over-day deltas |
| facts | `fct_video_growth` | video: views at 1d / 7d / 30d |
| marts | `mart_video_performance` | video: `performance_index` = 7-day views ÷ channel's median |
| marts | `mart_upload_timing`, `mart_season_effect`, `mart_own_video_retention` | analysis-ready |

## Design decisions

- **Never call `search.list`** (100 units). Uploads come from each channel's uploads playlist (1 unit / 50 videos),
  so 200 channels and ~20k videos cost about 600 of the 10,000 free daily units.
- **Incremental extraction:** a high-water mark per channel means each run only pages through new uploads.
- **Tracking window:** each video is re-snapshotted daily for `TRACK_DAYS` (default 90) and then aged out.
- **Raw payload kept as JSON:** API schema changes never break ingestion; parsing happens in dbt.
- **Channel list is config, not code:** removing a channel from `config/channels.yaml` stops its tracking on the next run and drops it from the marts.
- **Idempotent and re-runnable:** duplicate snapshots are deduped in the warehouse (latest per video per day).
- **Normalized metric:** comparing raw views across a 5k-sub and a 5M-sub channel is meaningless, so every
  video is scored against its own channel's baseline.
- **Quota guard:** the client stops before exceeding `QUOTA_BUDGET` and saves state, so the next run resumes.

## Setup

```bash
git clone <this repo> && cd fortnite-creator-pipeline
python -m venv .venv && source .venv/bin/activate
make install
cp .env.example .env        # add your API key
```

1. **API key:** Google Cloud Console → enable **YouTube Data API v3** → Credentials → API key → put it in `.env`.
2. **Channels:** edit `config/channels.yaml` (your channel with `is_own: true`, then 100-200 Fortnite creators
   across small / mid / large tiers). Run `make resolve` to check every handle resolves.
3. **First run:** `make daily` then `make transform`. Query `warehouse.duckdb` with the DuckDB CLI or Power BI.
4. **Own-channel analytics (optional):** enable **YouTube Analytics API**, create a Desktop OAuth client,
   save it as `scripts/client_secret.json`, run `python scripts/get_refresh_token.py`, copy the values into `.env`,
   then `make own` and `cd dbt && dbt build --profiles-dir . --vars '{own_channel: true}'`.

## Scheduling

- **GitHub Actions (runs daily, free, laptop can be off):** `.github/workflows/daily_collect.yml` runs at ~5 AM Central,
  appends gzipped JSONL snapshots and the pipeline state to this repo's **`data` branch**, and commits them.
  Repo secrets: `YOUTUBE_API_KEY` (+ `YT_OAUTH_CLIENT_ID`, `YT_OAUTH_CLIENT_SECRET`, `YT_OAUTH_REFRESH_TOKEN` for own-channel analytics).
- **Local analysis:** `make report` pulls the `data` branch into `.datastore/` and rebuilds the DuckDB warehouse.
- **Airflow (optional):** `docker compose up -d` → http://localhost:8080 runs the same steps as a DAG while your machine is on.

Raw records are trimmed to the fields the warehouse uses before storage (~40x smaller than the full API payload),
so months of daily snapshots for ~35 channels stay in the low tens of MB.

## Maintenance

- When a new Fortnite season starts, add a row to `dbt/seeds/fortnite_seasons.csv` and fill in the previous
  season's `end_date`. The open-ended last row covers the current season.
- `dbt build` runs schema tests (unique keys, relationships, accepted values) and custom tests
  (one row per video per day; warns on large view-count drops).

## Testing

`make test` runs unit tests against a fake YouTube API: backfill window, incremental loads, pagination,
aging out old videos, quota-budget handling, and a check that `search.list` is never called.

## Example questions to answer once ~4 weeks of data exist

```sql
-- Best upload slots for long-form
select * from mart_upload_timing where not is_short order by median_performance_index desc limit 10;

-- Season launch effect
select * from mart_season_effect order by is_short, season_phase;

-- Your best videos vs your own baseline
select title, performance_index, avg_view_pct from mart_own_video_retention order by performance_index desc;
```
