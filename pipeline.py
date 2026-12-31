"""Load USGS weekly observations and publish a portable dashboard dataset."""

import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
import httpx
import psycopg
from psycopg.rows import dict_row

URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_week.geojson"
ROOT = Path(__file__).parent


def number(x, low, high):
    if type(x) not in (int, float) or not math.isfinite(x) or not low <= x <= high:
        raise ValueError("outside measurement limits")
    return x


def parse(f):
    p = f["properties"]
    if f["geometry"]["type"] != "Point":
        raise ValueError("expected a point")
    lon, lat, depth = f["geometry"]["coordinates"]
    key = f["id"]
    if (
        not isinstance(key, str)
        or not key.isascii()
        or not key.isalnum()
        or len(key) > 64
    ):
        raise ValueError("bad id")
    place = p.get("place") or "Unspecified"
    if not isinstance(place, str) or len(place) > 512 or "\0" in place:
        raise ValueError("bad label")
    return (
        key,
        place,
        number(p["mag"], -5, 12),
        number(lon, -180, 180),
        number(lat, -90, 90),
        number(depth, -100, 1000),
        number(p["time"], 0, 4102444800000),
        number(p["updated"], 0, 4102444800000),
    )


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def ingest(feed):
    rows = []
    for event in feed["features"]:
        try:
            rows.append(parse(event))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    if not rows:
        raise ValueError("empty batch, keeping previous snapshot")
    generated = number(feed["metadata"]["generated"], 0, 4102444800000)
    with connect() as conn:
        conn.execute((ROOT / "schema.sql").read_text())
        conn.execute("SELECT pg_advisory_xact_lock(7021)")
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO events VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT(id) DO UPDATE SET
                (place,mag,lon,lat,depth,occurred,revision) =
                (excluded.place,excluded.mag,excluded.lon,excluded.lat,excluded.depth,excluded.occurred,excluded.revision)
                WHERE excluded.revision>events.revision""",
                rows,
            )
            changed = cur.rowcount
        rejected = len(feed["features"]) - len(rows)
        conn.execute(
            "INSERT INTO loads VALUES (now(),%s,%s,%s,%s)",
            (generated, len(rows), rejected, changed),
        )
        conn.execute(
            "DELETE FROM events WHERE occurred < %s", (generated - 30 * 86400000,)
        )
    return dict(accepted=len(rows), rejected=rejected, changed=changed)


def snapshot():
    with connect() as conn:
        run = conn.execute(
            "SELECT generated,rejected FROM loads ORDER BY generated DESC LIMIT 1"
        ).fetchone()
        events = conn.execute(
            """SELECT * FROM events WHERE occurred BETWEEN %s AND %s
                                ORDER BY occurred DESC,id""",
            (run["generated"] - 7 * 86400000, run["generated"]),
        ).fetchall()
        return dict(**run, events=events)


def refresh():
    with httpx.Client(transport=httpx.HTTPTransport(retries=2), timeout=35) as client:
        res = client.get(URL)
        res.raise_for_status()
        return ingest(res.json())


if __name__ == "__main__":
    print(refresh())
    data = snapshot()
    print("Weekly rows:", len(data["events"]))
    out = ROOT / "docs" / "week.json"
    out.parent.mkdir(exist_ok=True)
    out.with_suffix(".tmp").write_text(json.dumps(data), encoding="utf8")
    out.with_suffix(".tmp").replace(out)
