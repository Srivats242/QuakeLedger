const $ = (id) => document.getElementById(id);
let events = [],
  filtered = [],
  limit = 25;
const date = (t) => new Date(t).toISOString().slice(0, 16).replace("T", " ");
function draw() {
  filtered = events
    .filter(
      (e) =>
        e.mag >= +$("mag").value &&
        e.place.toLowerCase().includes($("search").value.toLowerCase().trim()),
    )
    .sort((a, b) => b[$("sort").value] - a[$("sort").value]);
  const n = filtered.length,
    depths = filtered.map((e) => e.depth).sort((a, b) => a - b);
  const median = n
    ? (
        (depths[Math.floor(n / 2)] + depths[Math.floor((n - 1) / 2)]) /
        2
      ).toFixed(1) + " km"
    : "—";
  $("summary").innerHTML = [
    ["Matching events", n],
    ["Peak magnitude", n ? Math.max(...filtered.map((e) => e.mag)) : "—"],
    ["Median depth", median],
  ]
    .map(
      ([k, v]) =>
        "<article><small>" + k + "</small><strong>" + v + "</strong></article>",
    )
    .join("");
  const days = {};
  for (const e of events) days[date(e.occurred).slice(5, 10)] = 0;
  for (const e of filtered) days[date(e.occurred).slice(5, 10)]++;
  const peak = Math.max(...Object.values(days), 1);
  $("plot").innerHTML = n
    ? Object.entries(days)
        .reverse()
        .map(
          ([k, v]) =>
            '<div style="height:' +
            (v * 100) / peak +
            '%"><b>' +
            v +
            "</b><small>" +
            k +
            "</small></div>",
        )
        .join("")
    : "No matches. Try a broader filter.";
  $("rows").replaceChildren();
  for (const e of filtered.slice(0, limit)) {
    const row = $("rows").insertRow();
    row.insertCell().textContent = date(e.occurred);
    const a = document.createElement("a");
    a.href =
      "https://earthquake.usgs.gov/earthquakes/eventpage/" +
      encodeURIComponent(e.id);
    a.textContent = e.place;
    row.insertCell().append(a);
    row.insertCell().textContent = e.mag;
    row.insertCell().textContent = e.depth.toFixed(1) + " km";
  }
  $("more").hidden = n <= limit;
  $("download").disabled = !n;
}
async function load(live) {
  $("sync").disabled = true;
  try {
    const r = await fetch(
      live
        ? "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_week.geojson"
        : "week.json",
    );
    if (!r.ok) throw Error();
    const d = await r.json();
    events = live
      ? d.features.map(({ id, properties: p, geometry: g }) => ({
          id,
          place: p.place || "Unspecified",
          occurred: p.time,
          mag: p.mag,
          depth: g.coordinates[2],
          lon: g.coordinates[0],
          lat: g.coordinates[1],
          revision: p.updated,
        }))
      : d.events;
    events.sort((a, b) => b.occurred - a.occurred);
    $("statusText").textContent =
      (live ? "Live feed" : "PostgreSQL snapshot") +
      " · " +
      date(live ? d.metadata.generated : d.generated) +
      " UTC";
    draw();
  } catch {
    $("statusText").textContent =
      "Could not update. Showing available records.";
  } finally {
    $("sync").disabled = false;
  }
}
for (const key of ["mag", "search", "sort"])
  $(key).oninput = () => {
    limit = 25;
    draw();
  };
$("more").onclick = () => {
  limit += 25;
  draw();
};
$("sync").onclick = () => load(true);
$("download").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(filtered)], { type: "application/json" }),
  );
  a.download = "events.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
load(false);
