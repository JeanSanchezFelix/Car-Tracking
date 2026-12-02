"""Show a vehicle's ordered pings and associated trip IDs for a time range."""

from datetime import UTC, datetime, timedelta

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import api_client as api
import map_tools

QUERY_KEY = "breadcrumb_query"

st.title("Vehicle breadcrumb")
st.caption("Choose a vehicle and UTC time range to trace its recorded location pings.")

try:
    vehicles = api.get_vehicles()
except api.ApiError as exc:
    st.error(str(exc))
    st.stop()

if not vehicles:
    st.info("No vehicles are available.")
    st.stop()

vehicle_by_id = {row["vehicle_id"]: row for row in vehicles}
vehicle_id = st.selectbox(
    "Vehicle",
    options=list(vehicle_by_id),
    format_func=lambda vid: f"{vehicle_by_id[vid]['plate_number']} (ID {vid})",
)

try:
    trips = api.get_vehicle_trips(vehicle_id)
except api.ApiError as exc:
    st.error(str(exc))
    st.stop()

dated_trips = [row for row in trips if row["start_ts"] and row["end_ts"]]
if dated_trips:
    latest_trip = max(dated_trips, key=lambda row: (row["start_ts"], row["trip_id"]))
    default_start = datetime.fromisoformat(latest_trip["start_ts"].replace("Z", "+00:00"))
    default_end = datetime.fromisoformat(latest_trip["end_ts"].replace("Z", "+00:00"))
    st.caption(f"Time inputs default to recorded trip {latest_trip['trip_id']}.")
else:
    default_end = datetime.now(UTC)
    default_start = default_end - timedelta(days=1)
    st.caption("No recorded trips for this vehicle; enter a time range to search its pings.")

with st.form(f"breadcrumb_form_{vehicle_id}"):
    start_col, end_col = st.columns(2)
    start_date = start_col.date_input("Start date (UTC)", value=default_start.date())
    start_time = start_col.time_input("Start time (UTC)", value=default_start.time().replace(tzinfo=None), step=1)
    end_date = end_col.date_input("End date (UTC)", value=default_end.date())
    end_time = end_col.time_input("End time (UTC)", value=default_end.time().replace(tzinfo=None), step=1)
    submitted = st.form_submit_button("Show breadcrumb", type="primary")

if submitted:
    start = datetime.combine(start_date, start_time, tzinfo=UTC)
    end = datetime.combine(end_date, end_time, tzinfo=UTC)
    if start > end:
        st.session_state.pop(QUERY_KEY, None)
        st.error("Start must not be later than end.")
    else:
        st.session_state[QUERY_KEY] = (vehicle_id, start.isoformat(), end.isoformat())

query = st.session_state.get(QUERY_KEY)
if query is None or query[0] != vehicle_id:
    st.stop()

try:
    with st.spinner("Loading the breadcrumb from the REST API..."):
        pings = api.get_vehicle_breadcrumb(*query)
except api.ApiError as exc:
    st.error(str(exc))
    st.stop()

if not pings:
    st.info("No location pings with coordinates were recorded in this time range.")
    st.stop()

trip_ids = sorted({row["trip_id"] for row in pings if row["trip_id"] is not None})
st.write("**Trip ID:** " + (", ".join(map(str, trip_ids)) if trip_ids else "No associated trip"))
st.caption(f"{len(pings)} location pings, ordered by timestamp.")

points = [
    [row["geom"]["coordinates"][1], row["geom"]["coordinates"][0]]
    for row in pings
]
m = map_tools.base_map(None)
if len(points) > 1:
    folium.PolyLine(points, color="#1769aa", weight=4, opacity=0.9).add_to(m)
folium.Marker(points[0], tooltip="Start", icon=folium.Icon(color="green")).add_to(m)
folium.Marker(points[-1], tooltip="End", icon=folium.Icon(color="red")).add_to(m)
if len(points) > 1:
    m.fit_bounds(points)
st_folium(m, key=f"breadcrumb_map_{vehicle_id}_{query[1]}_{query[2]}", height=550, use_container_width=True)

st.subheader("Pings in this breadcrumb")
st.dataframe(
    pd.DataFrame(pings, columns=["ping_id", "ts", "speed_kph", "trip_id"]),
    hide_index=True,
    width="stretch",
    column_config={
        "ping_id": st.column_config.NumberColumn("Ping ID", format="%d"),
        "ts": "Timestamp (UTC)",
        "speed_kph": st.column_config.NumberColumn("Speed (km/h)"),
        "trip_id": st.column_config.NumberColumn("Trip ID", format="%d"),
    },
)
