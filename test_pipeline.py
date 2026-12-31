import json, os
from pathlib import Path
import pytest
from pipeline import parse, ingest, snapshot

cases = [
    json.loads(line)
    for line in Path("tests/cases.jsonl").read_text(encoding="utf8").splitlines()
]


@pytest.mark.parametrize("case", cases, ids=[x["raw"]["id"] for x in cases])
def test_usgs(case):
    assert list(parse(case["raw"])) == case["expected"]


@pytest.mark.parametrize("bad", [None, False, "4.5", float("nan"), -10, 15])
def test_magnitude(bad):
    from copy import deepcopy

    row = deepcopy(cases[0]["raw"])
    row["properties"]["mag"] = bad
    with pytest.raises(ValueError):
        parse(row)


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="requires disposable postgres"
)
def test_replay(monkeypatch):
    from copy import deepcopy

    monkeypatch.setenv("DATABASE_URL", os.environ["TEST_DATABASE_URL"])
    f = deepcopy(cases[0]["raw"])
    f["id"] = "testrevision"
    p = f["properties"]
    feed = {"metadata": {"generated": p["time"] + 10}, "features": [f, {}]}
    assert ingest(feed)["rejected"] == 1
    assert ingest(feed)["changed"] == 0
    p["updated"] += 1
    p["place"] = "Revised"
    assert ingest(feed)["changed"] == 1
    p["updated"] -= 1
    p["place"] = "Old"
    assert ingest(feed)["changed"] == 0
    assert [e["place"] for e in snapshot()["events"] if e["id"] == f["id"]] == [
        "Revised"
    ]
