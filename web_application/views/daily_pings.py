import pandas as pd
import streamlit as st

import api_client as api

st.title("Daily ping count")
st.caption(
    "Number of location pings registered per day. The REST API calculates the counts from the "
    "project dataset; each day is a UTC calendar day."
)

try:
    with st.spinner("Loading the daily ping counts from the REST API..."):
        rows = api.get_daily_ping_counts()
except api.ApiError as exc:
    st.error(str(exc))
    st.stop()

if not rows:
    st.info("There are no location pings in the database yet.")
    st.stop()

counts = pd.DataFrame(rows)
counts["day"] = pd.to_datetime(counts["day"])
busiest = counts.loc[counts["ping_count"].idxmax()]

# The API lists only the days that have pings. The days in between are filled in with 0, so the
# chart shows them as empty days instead of pushing the neighbouring days together.
all_days = pd.date_range(counts["day"].min(), counts["day"].max(), freq="D")
chart_data = (
    counts.set_index("day")["ping_count"]
    .reindex(all_days, fill_value=0)
    .rename_axis("Day")
    .rename("Pings")
    .reset_index()
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total pings", f"{counts['ping_count'].sum():,}")
c2.metric("Days with pings", f"{len(counts)} of {len(all_days)}")
c3.metric("Busiest day", busiest["day"].strftime("%Y-%m-%d"))
c4.metric("Pings on the busiest day", f"{busiest['ping_count']:,}")

st.bar_chart(chart_data, x="Day", y="Pings", x_label="Day", y_label="Number of pings")

with st.expander("Show the numbers behind the chart"):
    table = counts.assign(day=counts["day"].dt.strftime("%Y-%m-%d")).rename(
        columns={"day": "Day", "ping_count": "Pings"}
    )
    st.dataframe(table, hide_index=True)

if st.button("Reload data from API"):
    api.clear_cache()
    st.rerun()
