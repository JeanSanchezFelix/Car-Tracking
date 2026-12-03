"""Road segments map and table, both derived from one API result."""

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import api_client as api
import map_tools

BBOX_KEY = "roads_bbox"

st.title("Road segments")
bbox = st.session_state.get(BBOX_KEY)

try:
    with st.spinner("Loading road segments from the REST API..."):
        collection = api.get_road_segments(bbox)
except api.ApiError as exc:
    st.error(str(exc))
    st.stop()

features = collection["features"]
map_col, side_col = st.columns([3, 1], gap="medium")

with map_col:
    m = map_tools.base_map(bbox)
    layer = None
    if features:
        layer = folium.GeoJson(
            collection,
            name="Road segments",
            style_function=lambda _: {"color": "#1769aa", "weight": 3},
            highlight_function=lambda _: {"color": "#e67e22", "weight": 6},
            tooltip=folium.GeoJsonTooltip(fields=["name"], aliases=["Street"]),
            popup=folium.GeoJsonPopup(
                fields=["name", "speed_limit_kph"],
                aliases=["Street", "Speed limit (km/h)"],
            ),
        ).add_to(m)
    # The full road dataset spans a wide area; keep the initial view on Mayagüez.
    # An explicit bbox still gets an exact fitted view.
    if bbox is not None:
        map_tools.fit_map(m, bbox, layer)
    output = st_folium(
        m,
        key=map_tools.map_key("roads_map", bbox),
        height=600,
        use_container_width=True,
        returned_objects=["all_drawings"],
    )

new_bbox = map_tools.drawn_bbox(output)
if new_bbox is not None and new_bbox != bbox:
    st.session_state[BBOX_KEY] = new_bbox
    st.rerun()

with side_col:
    st.caption("Click a road segment to see its street name and speed limit.")

    st.divider()
    map_tools.bbox_controls(BBOX_KEY)

    st.divider()
    if st.button("Reload data from API", width="stretch"):
        api.clear_cache()
        st.rerun()

st.subheader(f"Road segments on the map ({len(features)})")
table = pd.DataFrame(
    [feature["properties"] for feature in features],
    columns=["road_id", "name", "speed_limit_kph"],
)
st.dataframe(
    table,
    hide_index=True,
    width="stretch",
    column_config={
        "road_id": st.column_config.NumberColumn("ID", format="%d"),
        "name": "Street name",
        "speed_limit_kph": st.column_config.NumberColumn("Speed limit (km/h)", format="%d"),
    },
)
