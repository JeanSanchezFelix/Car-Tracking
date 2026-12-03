"""Every call the frontend makes to the Phase II REST API lives here.

The web application never talks to PostgreSQL directly; it only uses these helpers.
"""

import os

import requests
import streamlit as st

API_BASE_URL = os.environ.get(
    "API_BASE_URL", "https://car-tracking-290t.onrender.com/api/v1"
).rstrip("/")

TIMEOUT = 60  # Render free instances can take a while to wake up
PAGE_SIZE = 500
ROAD_PAGE_SIZE = 5000


class ApiError(Exception):
    pass


def _get(path: str, params: dict | None = None) -> dict:
    try:
        response = requests.get(f"{API_BASE_URL}{path}", params=params, timeout=TIMEOUT)
    except requests.RequestException as exc:
        raise ApiError(f"Could not reach the REST API: {exc}") from exc
    if response.status_code != 200:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise ApiError(f"API error {response.status_code}: {detail}")
    return response.json()


def _get_all(path: str, params: dict | None = None) -> list[dict]:
    """Walk limit/offset pages until every item has been read."""
    params = dict(params or {})
    items: list[dict] = []
    offset = 0
    while True:
        page = _get(path, {**params, "limit": PAGE_SIZE, "offset": offset})
        items.extend(page["items"])
        offset += PAGE_SIZE
        if offset >= page["count"] or not page["items"]:
            return items


def bbox_to_param(bbox: tuple[float, float, float, float] | None) -> str | None:
    return None if bbox is None else ",".join(str(v) for v in bbox)


# ---------- parking areas ----------
@st.cache_data(ttl=300, show_spinner=False)
def get_parking_areas(bbox: tuple[float, float, float, float] | None = None) -> dict:
    """Fetch parking polygons in pages through one GeoJSON collection route."""
    params = {"bbox": bbox_to_param(bbox)} if bbox is not None else {}
    features: list[dict] = []
    offset = 0
    while True:
        page = _get("/parking-areas/geojson", {**params, "limit": PAGE_SIZE, "offset": offset})
        features.extend(page["features"])
        offset += len(page["features"])
        if offset >= page["count"] or not page["features"]:
            break
    return {"type": "FeatureCollection", "features": features}


@st.cache_data(ttl=300, show_spinner=False)
def get_road_segments(bbox: tuple[float, float, float, float] | None = None) -> dict:
    """Fetch every road feature through the API's GeoJSON route."""
    params = {"bbox": bbox_to_param(bbox)} if bbox is not None else {}
    features: list[dict] = []
    offset = 0
    while True:
        page = _get("/road-segments/geojson/bbox", {**params, "limit": ROAD_PAGE_SIZE, "offset": offset})
        features.extend(page["features"])
        offset += len(page["features"])
        if offset >= page["count"] or not page["features"]:
            break
    return {"type": "FeatureCollection", "features": features}


@st.cache_data(ttl=300, show_spinner=False)
def get_latest_vehicle_pings(bbox: tuple[float, float, float, float] | None = None) -> dict:
    """Fetch the API-selected newest ping per vehicle, with optional latest-location bbox."""
    params = {"bbox": bbox_to_param(bbox)} if bbox is not None else {}
    features: list[dict] = []
    offset = 0
    while True:
        page = _get("/location-pings/latest", {**params, "limit": PAGE_SIZE, "offset": offset})
        features.extend(page["features"])
        offset += len(page["features"])
        if offset >= page["count"] or not page["features"]:
            break
    return {"type": "FeatureCollection", "features": features}


@st.cache_data(ttl=300, show_spinner=False)
def get_vehicles() -> list[dict]:
    return _get_all("/vehicles")


@st.cache_data(ttl=300, show_spinner=False)
def get_vehicle_trips(vehicle_id: int) -> list[dict]:
    return _get_all(f"/vehicles/{vehicle_id}/trips")


@st.cache_data(ttl=300, show_spinner=False)
def get_vehicle_breadcrumb(vehicle_id: int, from_ts: str, to_ts: str) -> list[dict]:
    """Read every ordered ping in the requested interval, including its trip_id."""
    return _get_all(
        f"/vehicles/{vehicle_id}/breadcrumb",
        {"from_ts": from_ts, "to_ts": to_ts},
    )


def clear_cache() -> None:
    st.cache_data.clear()


# authentication
def _post(path: str, payload: dict) -> dict:
    """POST JSON to the API. If the API answers with an error, its own message is raised as an ApiError."""
    try:
        response = requests.post(f"{API_BASE_URL}{path}", json=payload, timeout=TIMEOUT)
    except requests.RequestException as exc:
        raise ApiError(f"Could not reach the REST API: {exc}") from exc
    if response.status_code >= 400:
        try:
            detail = response.json()["detail"]
        except (ValueError, KeyError, TypeError):
            detail = None
        if not isinstance(detail, str):  # e.g. an HTML error page while the server is waking up
            detail = f"The server answered with an error ({response.status_code}). Please try again."
        raise ApiError(detail[:1].upper() + detail[1:])
    return response.json()


def signup(username: str, password: str) -> dict:
    """POST /auth/signup. Returns {"user_id", "username", "created_at"}."""
    return _post("/auth/signup", {"username": username, "password": password})


def login(username: str, password: str) -> dict:
    """POST /auth/login. Returns {"message", "user_id", "username"}. Wrong credentials raise ApiError."""
    return _post("/auth/login", {"username": username, "password": password})


# daily ping count
@st.cache_data(ttl=300, show_spinner=False)
def get_daily_ping_counts() -> list[dict]:
    """Pings registered per day: [{"day": "YYYY-MM-DD", "ping_count": <number>}, ...].
    The API lists only the days that have at least one ping."""
    return _get("/location-pings/daily-counts")["items"]
