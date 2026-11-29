"""Map helpers shared by every map page: base map, bbox drawing and bbox form."""

import folium
import streamlit as st
from folium.plugins import Draw

MAYAGUEZ = (18.2013, -67.1397)
DEFAULT_BBOX = (-67.16, 18.19, -67.13, 18.22)  # minLon, minLat, maxLon, maxLat
BBOX_COLOR = "#d29922"

Bbox = tuple[float, float, float, float]


def base_map(bbox: Bbox | None) -> folium.Map:
    """OpenStreetMap base layer, a rectangle draw tool, and the active bbox outlined."""
    m = folium.Map(location=MAYAGUEZ, zoom_start=14, tiles="OpenStreetMap", control_scale=True)
    Draw(
        export=False,
        draw_options={
            "rectangle": {"shapeOptions": {"color": BBOX_COLOR}},
            "polyline": False,
            "polygon": False,
            "circle": False,
            "marker": False,
            "circlemarker": False,
        },
        edit_options={"edit": False, "remove": False},
    ).add_to(m)
    if bbox is not None:
        min_lon, min_lat, max_lon, max_lat = bbox
        folium.Rectangle(
            bounds=[[min_lat, min_lon], [max_lat, max_lon]],
            color=BBOX_COLOR,
            weight=2,
            fill=False,
            dash_array="6 6",
            tooltip="Active bbox filter",
        ).add_to(m)
    return m


def fit_map(m: folium.Map, bbox: Bbox | None, layer: folium.GeoJson | None) -> None:
    """Zoom to the bbox if one is set, otherwise to the data on the map."""
    if bbox is not None:
        min_lon, min_lat, max_lon, max_lat = bbox
        m.fit_bounds([[min_lat, min_lon], [max_lat, max_lon]])
    elif layer is not None:
        m.fit_bounds(layer.get_bounds())


def drawn_bbox(map_output: dict | None) -> Bbox | None:
    """The bbox of the most recent rectangle drawn on the map, if any."""
    drawings = (map_output or {}).get("all_drawings") or []
    if not drawings:
        return None
    ring = drawings[-1]["geometry"]["coordinates"][0]
    lons = [p[0] for p in ring]
    lats = [p[1] for p in ring]
    box = (min(lons), min(lats), max(lons), max(lats))
    box = tuple(round(v, 6) for v in box)
    if box[0] >= box[2] or box[1] >= box[3]:
        return None
    return box


def clicked_feature(map_output: dict | None, id_field: str) -> dict | None:
    """Properties of the data feature the user last clicked (ignores drawn rectangles)."""
    feature = (map_output or {}).get("last_active_drawing") or {}
    props = feature.get("properties") or {}
    return props if id_field in props else None


def map_key(prefix: str, bbox: Bbox | None) -> str:
    """A new key per bbox resets the map widget, so an old drawing is never re-applied."""
    return f"{prefix}_{'all' if bbox is None else '_'.join(map(str, bbox))}"


def bbox_controls(state_key: str) -> None:
    """Sidebar-style controls: coordinate form, clear button, and the active bbox."""
    current: Bbox | None = st.session_state.get(state_key)

    st.markdown("**Bounding box filter**")
    st.caption("Draw a rectangle on the map with the ▭ tool, or type coordinates.")

    defaults = current or DEFAULT_BBOX
    with st.form(f"{state_key}_form", border=True):
        c1, c2 = st.columns(2)
        min_lon = c1.number_input("Min longitude", -180.0, 180.0, defaults[0], format="%.6f")
        min_lat = c2.number_input("Min latitude", -90.0, 90.0, defaults[1], format="%.6f")
        max_lon = c1.number_input("Max longitude", -180.0, 180.0, defaults[2], format="%.6f")
        max_lat = c2.number_input("Max latitude", -90.0, 90.0, defaults[3], format="%.6f")
        submitted = st.form_submit_button("Apply bbox", type="primary", width="stretch")

    if submitted:
        if min_lon >= max_lon or min_lat >= max_lat:
            st.error("Min values must be smaller than max values.")
        else:
            st.session_state[state_key] = (min_lon, min_lat, max_lon, max_lat)
            st.rerun()

    if current is not None:
        st.success(
            f"Filtering to\n\nlon {current[0]:.5f} → {current[2]:.5f}\n\n"
            f"lat {current[1]:.5f} → {current[3]:.5f}"
        )
        if st.button("Clear bbox", width="stretch"):
            del st.session_state[state_key]
            st.rerun()
    else:
        st.info("No bbox filter: showing everything.")
