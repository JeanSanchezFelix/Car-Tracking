"""One latest ping per vehicle, shown on a map and in a matching table."""

from html import escape

import folium
import pandas as pd
import streamlit as st
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

import api_client as api
import map_tools

BBOX_KEY = "latest_pings_bbox"

st.title("Latest vehicle pings")
bbox = st.session_state.get(BBOX_KEY)

try:
    with st.spinner("Loading each vehicle's latest ping from the REST API..."):
        collection = api.get_latest_vehicle_pings(bbox)
except api.ApiError as exc:
    st.error(str(exc))
    st.stop()

features = collection["features"]
map_col, side_col = st.columns([3, 1], gap="medium")

with map_col:
    m = map_tools.base_map(bbox)
    markers = MarkerCluster(
        name="Vehicles",
        options={"showCoverageOnHover": False, "spiderfyOnMaxZoom": True},
    ).add_to(m)
    for feature in features:
        properties = feature["properties"]
        coordinates = feature["geometry"]["coordinates"]
        speed = properties["speed_kph"]
        plate = escape(properties["plate_number"] or "Unknown")
        detail = (
            f"Vehicle ID: {properties['vehicle_id']}<br>"
            f"Plate: {plate}<br>"
            f"Ping ID: {properties['ping_id']}<br>"
            f"Timestamp: {properties['ts']}<br>"
            f"Speed: {'Unknown' if speed is None else f'{speed} km/h'}"
        )
        folium.Marker(
            location=[coordinates[1], coordinates[0]],
            tooltip=plate,
            popup=folium.Popup(detail, max_width=300),
            icon=folium.Icon(color="blue", icon="car", prefix="fa"),
        ).add_to(markers)
    if bbox is not None:
        map_tools.fit_map(m, bbox, None)
    output = st_folium(
        m,
        key=map_tools.map_key("latest_pings_map", bbox),
        height=600,
        use_container_width=True,
        returned_objects=["all_drawings"],
    )

new_bbox = map_tools.drawn_bbox(output)
if new_bbox is not None and new_bbox != bbox:
    st.session_state[BBOX_KEY] = new_bbox
    st.rerun()

with side_col:
    st.caption("Numbered circles show how many vehicles are close together. Click one to zoom in or separate the markers, then click a car for its latest ping details.")
    st.divider()
    map_tools.bbox_controls(BBOX_KEY)
    st.divider()
    if st.button("Reload data from API", width="stretch"):
        api.clear_cache()
        st.rerun()

st.subheader(f"Latest pings on the map ({len(features)})")
table = pd.DataFrame(
    [feature["properties"] for feature in features],
    columns=["vehicle_id", "plate_number", "ping_id", "ts", "speed_kph"],
)
st.dataframe(
    table,
    hide_index=True,
    width="stretch",
    column_config={
        "vehicle_id": st.column_config.NumberColumn("Vehicle ID", format="%d"),
        "plate_number": "Plate number",
        "ping_id": st.column_config.NumberColumn("Ping ID", format="%d"),
        "ts": "Timestamp",
        "speed_kph": st.column_config.NumberColumn("Speed (km/h)"),
    },
)
