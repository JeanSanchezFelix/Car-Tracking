import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import api_client as api
import map_tools

BBOX_KEY = "parking_bbox"

st.title("Parking areas")

bbox = st.session_state.get(BBOX_KEY)

try:
    with st.spinner("Loading parking areas from the REST API..."):
        collection = api.get_parking_areas(bbox)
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
            name="Parking areas",
            style_function=lambda _: {"color": "#1f6feb", "weight": 2, "fillOpacity": 0.25},
            highlight_function=lambda _: {"weight": 4, "fillOpacity": 0.5},
            tooltip=folium.GeoJsonTooltip(fields=["name"], aliases=["Parking area"]),
            popup=folium.GeoJsonPopup(
                fields=["parking_area_id", "capacity"], aliases=["ID", "Capacity"]
            ),
        ).add_to(m)
    map_tools.fit_map(m, bbox, layer)

    output = st_folium(
        m,
        key=map_tools.map_key("parking_map", bbox),
        height=600,
        use_container_width=True,
        returned_objects=["all_drawings", "last_active_drawing"],
    )

# A rectangle drawn on the map becomes the new bbox filter.
new_bbox = map_tools.drawn_bbox(output)
if new_bbox is not None and new_bbox != bbox:
    st.session_state[BBOX_KEY] = new_bbox
    st.rerun()

with side_col:
    selected = map_tools.clicked_feature(output, "parking_area_id")
    st.markdown("**Selected parking area**")
    if selected:
        c1, c2 = st.columns(2)
        c1.metric("ID", selected["parking_area_id"])
        c2.metric("Capacity", "—" if selected["capacity"] is None else selected["capacity"])
    else:
        st.caption("Click a parking area on the map.")

    st.divider()
    map_tools.bbox_controls(BBOX_KEY)

    st.divider()
    if st.button("Reload data from API", width="stretch"):
        api.clear_cache()
        st.rerun()

# The table is built from the same features drawn on the map.
st.subheader(f"Parking areas on the map ({len(features)})")
table = pd.DataFrame(
    [f["properties"] for f in features], columns=["parking_area_id", "name", "capacity"]
)
st.dataframe(
    table,
    hide_index=True,
    width="stretch",
    column_config={
        "parking_area_id": st.column_config.NumberColumn("ID", format="%d"),
        "name": "Name",
        "capacity": st.column_config.NumberColumn("Capacity", format="%d"),
    },
)
