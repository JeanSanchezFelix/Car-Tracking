# Car Tracking

Vehicle tracking system backed by PostgreSQL 17 + PostGIS. It loads the provided Parquet datasets and includes a FastAPI REST API (`backend/`) using handlers and DAOs, plus a Streamlit web application (`web_application/`) with login, maps, and a daily ping chart. The frontend reads data through the REST API, not directly from PostgreSQL.

## Deployed services

| Service | URL |
| --- | --- |
| Streamlit frontend | <https://car-tracking-map.onrender.com/> |
| REST API base | <https://car-tracking-290t.onrender.com/api/v1> |
| API docs | <https://car-tracking-290t.onrender.com/docs> |

## Team

- Luis Jomar Cruz Cruz / 802-22-9548
- Jean P. I. Sanchez Felix / 802-22-2411
- Pedro Juan Bonilla Morales / 841-22-4061

## Tech Stack

- PostgreSQL 17 + PostGIS (Docker)
- Python (ETL), Parquet as input format
- All geometries stored in WGS84 (SRID 4326)

## Project Structure

```txt
Car-Tracking/
|-- backend/
|   |-- main.py              # FastAPI entry point
|   `-- app/
|       |-- api/v1/handlers/ # Request validation and routes
|       |-- dao/             # SQL queries
|       |-- config/          # Database connection settings
|       `-- utils/           # Geometry, time, and validation helpers
|-- web_application/         # Streamlit pages and REST API client
|-- dataset/
|   |-- schemas/             # One CREATE TABLE script per table
|   `-- parquets/            # Input Parquet files
`-- scripts/etl_pipeline/
    |-- extract/             # Reads Parquet files
    |-- transform/           # Placeholder for transformations
    |-- load/                # Inserts data into PostgreSQL
    `-- main.py              # Runs the full pipeline
```

## Database Schema

12 tables:

- **Lookup:** `vehicle_kind`, `fuel_type`, `vehicle_status`
- **Fleet:** `vehicle_type`, `vehicle`, `driver`, `vehicle_assignment`
- **Geospatial:** `location_ping` (Point), `trip` (Points), `road_segment` (LineString), `parking_area` (Polygon)
- **Authentication:** `users`

Tables have foreign keys, so scripts must run in this order:

1. `vehicle_kind`, `fuel_type`, `vehicle_status`, `driver`, `parking_area`, `road_segment`
2. `vehicle_type`
3. `vehicle`
4. `vehicle_assignment`, `location_ping`, `trip`
5. `users`

Table Diagram:

```mermaid
classDiagram
direction BT
class driver {
   text first_name
   text last_name
   text license_number
   timestamp hired_at
   bigint driver_id
}
class fuel_type {
   text name
   bigint fuel_type_id
}
class location_ping {
   bigint vehicle_id
   timestamp ts
   Point geom
   double precision speed_kph
   double precision heading_deg
   bigint ping_id
}
class parking_area {
   text name
   bigint capacity
   Polygon geom
   timestamp created_at
   bigint parking_area_id
}
class road_segment {
   text name
   bigint speed_limit_kph
   LineString geom
   timestamp created_at
   boolean is_oneway
   text direction
   bigint road_id
}
class trip {
   bigint vehicle_id
   timestamp start_ts
   timestamp end_ts
   Point start_geom
   Point end_geom
   double precision distance_km
   bigint trip_id
}
class vehicle {
   bigint vehicle_type_id
   bigint vehicle_status_id
   text plate_number
   text make
   text model
   bigint year
   timestamp created_at
   bigint vehicle_id
}
class vehicle_assignment {
   bigint vehicle_id
   bigint driver_id
   timestamp assigned_from
   timestamp assigned_to
   bigint assignment_id
}
class vehicle_kind {
   text name
   bigint vehicle_kind_id
}
class vehicle_status {
   text name
   bigint vehicle_status_id
}
class vehicle_type {
   bigint vehicle_kind_id
   bigint fuel_type_id
   double precision emissions_rating
   timestamp created_at
   bigint vehicle_type_id
}
 
location_ping  -->  vehicle : vehicle_id
trip  -->  vehicle : vehicle_id
vehicle  -->  vehicle_status : vehicle_status_id
vehicle  -->  vehicle_type : vehicle_type_id
vehicle_assignment  -->  driver : driver_id
vehicle_assignment  -->  vehicle : vehicle_id
vehicle_type  -->  fuel_type : fuel_type_id
vehicle_type  -->  vehicle_kind : vehicle_kind_id
```

All geometry columns are stored with SRID 4326 (WGS84).

## Run the app locally

Apply [`dataset/schemas/users.sql`](dataset/schemas/users.sql) once to the local database before testing signup and login. Set the local database credentials through the existing environment configuration; do not commit them. From the repository root, install the frontend requirements and start the API:

```powershell
pip install -r web_application/requirements.txt
$env:DB_TARGET = "local"
uvicorn backend.main:app --port 8000
```

In another PowerShell terminal:

```powershell
Set-Location web_application
$env:API_BASE_URL = "http://127.0.0.1:8000/api/v1"
streamlit run app.py
```

For the Render frontend, set `API_BASE_URL` to the deployed API base URL. Deploy the API first, then the frontend, and verify the routes in `/docs` before the browser walkthrough.