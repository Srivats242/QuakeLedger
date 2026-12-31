# QuakeLedger

**[Live demo on Render](https://quakeledger.onrender.com/)** · [GitHub Pages backup](https://srivats242.github.io/QuakeLedger/)

Sync the USGS feed and filter the PostgreSQL data in Streamlit. The backup reads a saved snapshot and can refresh the current tab from USGS.

The free Render service may take about a minute to wake up. Use the backup for immediate access.

Explore earthquakes from the past seven days by location and magnitude.

## How it works

The Python client reads the [USGS GeoJSON API](https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_week.geojson), validates observations and converts each point into longitude, latitude and depth. PostgreSQL upserts newer revisions by event ID. The loads table records accepted, rejected and changed counts. A UTC view aggregates daily activity. The Streamlit dashboard queries PostgreSQL and exposes manual refresh, map, trends, filters, run history and export. The rolling table retains 30 days of observations. Events removed upstream may remain in the window until they age out.

The initial run accepted 385 events with zero rejections. Two replays each changed zero rows. The public static site reads docs/week.json. Refresh there only updates your current view. Run the pipeline again and publish that file to replace the shared snapshot.

## Run the full service

Set POSTGRES_PASSWORD to a new URL-safe local password before starting Compose. Open http://localhost:8511 and select Sync USGS. Compose stores data in a PostgreSQL volume. A standalone container starts temporary PostgreSQL unless DATABASE_URL is set. For scheduled ingestion, run `python pipeline.py` on a schedule with DATABASE_URL set. Use a separate disposable TEST_DATABASE_URL for the database test.

```sh
docker compose up --build
```

For a standalone Docker service use the included Dockerfile and expose port 7860. The demo has no paid dependencies.

## Verification

The local run passed 187 tests. To repeat with Python 3.11 in an isolated environment, run the following from this folder.

```sh
pip install -r requirements.txt pytest httpx
python -m pytest -q
```

The initial Git history was generated as a single batch with 180 individually committed regression examples. See [case design](tests/README.md).
