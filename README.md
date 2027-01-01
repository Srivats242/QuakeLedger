# QuakeLedger

**[Live demo on Render](https://quakeledger.onrender.com/)** · [GitHub Pages backup](https://srivats242.github.io/QuakeLedger/) · [Test runs](https://github.com/Srivats242/QuakeLedger/actions/workflows/check.yml)

QuakeLedger maps a week of earthquakes reported by the U.S. Geological Survey (USGS). You can filter by location or magnitude and check whether new reports changed the database. On the first recorded run, the pipeline accepted **385 USGS events** with zero rejections. Replaying the same feed twice changed **zero event rows** both times.

[![Daily event counts for the seven latest UTC dates in the saved snapshot. December 25 has 90 events and December 31 has 31.](media/example.svg)](https://quakeledger.onrender.com/)

## Choose a demo

| If you want to… | Open | First step |
| --- | --- | --- |
| See the map and update the database | [Live demo on Render](https://quakeledger.onrender.com/) | Choose **Sync USGS** after the service starts. |
| Browse immediately with no account | [GitHub Pages backup](https://srivats242.github.io/QuakeLedger/) | Choose **Magnitude 5+** and sort by **Largest first**. Refreshing from USGS changes only this tab. |

## Explore the live map

1. After syncing, check the event count, highest magnitude and median depth. Depth is measured in kilometers below the surface.
2. Raise **Minimum magnitude** to 5.0. The map, daily totals and table now describe the same filtered set. Try `Alaska` in **Location contains** and clear it if there are no matches.
3. Select **Download data** to save the filtered records as a JSON file, then expand **Pipeline history** to inspect the refresh.

Render may take a minute to start. The [backup](https://srivats242.github.io/QuakeLedger/) opens a [saved snapshot](docs/week.json) immediately. Check the feed timestamp before interpreting the numbers.

### Why can 385 accepted events mean zero changes?

**Accepted** counts reports that passed validation. **Rejected** counts malformed reports. **Changed** counts new events and newer corrections written to the database. If the same file arrives twice, the second load can accept every report without changing any events. A fresh download may include corrections, so its counts can differ.

## How a revised earthquake reaches the map

```mermaid
flowchart LR
  U[USGS GeoJSON] --> P[Python validation]
  P -->|Valid points| E[(PostgreSQL events)]
  P -->|Batch counts| L[(Load history)]
  E --> V[UTC daily view]
  E --> S[Seven-day snapshot]
  S --> D[Streamlit dashboard]
  L --> D
  S -->|CLI export| J[Static JSON backup]
```

The [Python client](pipeline.py) reads the [USGS magnitude 2.5+ weekly feed](https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_week.geojson). This abbreviated [source record](tests/cases.jsonl) shows why the event time and revision time are separate.

```json
{
  "id": "aka2026zxqghw",
  "geometry": {"type": "Point", "coordinates": [-150.161, 61.924, 52.2]},
  "properties": {
    "place": "20 km NNW of Willow, Alaska",
    "mag": 2.5, "time": 1798736888046, "updated": 1798736972145
  }
}
```

| [Database object](schema.sql) | What one row represents | How it changes |
| --- | --- | --- |
| `events` | One USGS ID, location, magnitude, depth and two millisecond timestamps | An incoming observation replaces it only when `updated` exceeds the stored revision. |
| `loads` | One successful batch with the feed timestamp and three counts | A replay still creates an audit row. Counts describe the batch as a whole. |
| `daily_activity` | A UTC date across retained observations | The view groups by occurrence time and computes count, peak magnitude and mean depth. |

Validation checks point geometry, coordinate ranges, numeric bounds and IDs. A batch with no valid points fails before writing. A database lock makes concurrent imports take turns writing changes. If a refresh fails, the [dashboard](dashboard.py) tries to show the last successful load.

## Reproduce the daily summary

This [query](analytics.sql) ran against PostgreSQL 16 with the 385 bundled events. The table shows the first three of seven returned dates.

```sql
SELECT day, observations, peak, round(mean_depth::numeric, 2) AS depth_km
FROM daily_activity
ORDER BY day DESC
LIMIT 7;
```

| Day in UTC | Events | Peak magnitude | Mean depth (km) |
| --- | ---: | ---: | ---: |
| 2026-12-31 | 31 | 6.0 | 63.68 |
| 2026-12-30 | 74 | 6.0 | 40.35 |
| 2026-12-29 | 40 | 5.3 | 48.80 |

**Reading the chart.** A rolling seven-day window can touch eight calendar dates. The query selects the seven latest dates, including a partial final day. Fresh loads will give different results. The warehouse retains 30 days and upstream removals can persist until they age out.

## Run and verify

Set `POSTGRES_PASSWORD` to a new URL-safe local password in your shell, then run `docker compose up --build`. Open [localhost:8511](http://localhost:8511/) and select **Sync USGS**. [Compose](compose.yaml) uses a PostgreSQL volume. The standalone [container](Dockerfile) listens on port 7860 and uses temporary PostgreSQL unless you supply `DATABASE_URL`.

To schedule ingestion, run `python pipeline.py` with `DATABASE_URL` configured. The command also replaces `docs/week.json`. Publish that file to update the backup.

**187 tests passed · 77% statement coverage of `pipeline.py`.** The [suite](test_pipeline.py) checks 180 feed records, six invalid magnitudes and a PostgreSQL replay with newer and stale edits. Set `TEST_DATABASE_URL` to a separate, disposable PostgreSQL database before running the commands below. Without it, pytest skips the replay test.

Run the tests from the repository root in a Python 3.11 virtual environment.

```sh
python -m pip install -r requirements.txt pytest httpx coverage
python -m coverage run -m pytest -q
python -m coverage report --include=pipeline.py
```

The coverage figure measures executed statements in `pipeline.py` only. The [test data notes](tests/README.md) explain how the examples were generated. The original history was assembled in one batch, including 180 separate regression case commits.
