import pandas as pd
import streamlit as st
from pipeline import connect, refresh, snapshot

st.set_page_config(page_title="QuakeLedger", layout="wide")
st.title("QuakeLedger")
st.caption("USGS • Seven days of seismic activity • UTC")
if st.button("Sync USGS"):
    try:
        st.success(refresh())
    except Exception:
        st.error("Sync unavailable. Showing the last successful load.")
try:
    report = snapshot()
except Exception:
    st.info("Configure DATABASE_URL and select Sync USGS to initialize the warehouse.")
    st.stop()
df = pd.DataFrame(report["events"])
if df.empty:
    st.warning("No recent records.")
    st.stop()
df["UTC"] = pd.to_datetime(df.occurred, unit="ms", utc=True)
threshold = st.sidebar.slider("Minimum magnitude", 2.5, 9.0, 2.5, 0.1)
region = st.sidebar.text_input("Location contains")
df = df[(df.mag >= threshold) & df.place.str.contains(region, case=False, regex=False)]
st.caption(f"Feed generated {pd.to_datetime(report['generated'], unit='ms', utc=True)}")
if df.empty:
    st.info("No matches. Lower the threshold or clear the location.")
    st.stop()
a, b, c = st.columns(3)
a.metric("Events", len(df))
b.metric("Peak magnitude", df.mag.max())
c.metric("Median depth", f"{df.depth.median():.1f} km")
st.map(df, latitude="lat", longitude="lon", zoom=0)
st.bar_chart(df.groupby(df.UTC.dt.date).size().rename("Events"))
st.dataframe(df[["UTC", "place", "mag", "depth", "id"]], hide_index=True)
st.download_button("Download data", df.to_json(orient="records"), "events.json")
with st.expander("Pipeline history"):
    with connect() as conn:
        st.dataframe(
            conn.execute("SELECT * FROM loads ORDER BY loaded DESC LIMIT 20").fetchall()
        )
