# Database Changelog

Schema and data changes to the project's PostgreSQL + PostGIS database, newest first.

- **Production:** Render PostgreSQL 17 + PostGIS. The connection details live only in environment variables, never in this repository.
- **Local development:** Docker container with the same schema.
- **SQL scripts:** [`dataset/schemas/`](dataset/schemas/), one `CREATE TABLE` script per table.

---

## 2026-11-29: New table `users` (Phase III)

| | |
| --- | --- |
| Type | Schema change: new table |
| Reason | Sign-up and login for the Phase III Streamlit web application |
| Script | [`dataset/schemas/users.sql`](dataset/schemas/users.sql) |
| Applied to local Docker | 2026-11-29 |
| Applied to Render (production) | 2026-11-29, verified 2026-11-30 |
| Author | Luis Jomar Cruz Cruz |
| Impact | Additive only. No existing table, column or row was changed, and the Phase II endpoints are unaffected. |

Columns:

| Column | Type | Constraints | Notes |
| --- | --- | --- | --- |
| `user_id` | `BIGINT` | `PRIMARY KEY` | Assigned by the API as `MAX(user_id) + 1`, the same pattern as the other tables |
| `username` | `TEXT` | `UNIQUE`, `NOT NULL` | 3 to 50 characters, checked by the API |
| `password_hash` | `TEXT` | `NOT NULL` | Stored as `pbkdf2_sha256$<iterations>$<salt>$<hash>`. The plain password is never stored. |
| `created_at` | `TIMESTAMP` | | UTC, set by the API when the account is created |

Data:

- The table starts empty. No rows come from the Phase I dataset.
- Rows are created only through `POST /api/v1/auth/signup`.
- Accounts created while testing are deleted before the oral exam.

Notes:

- The table is named `users` because `user` is a reserved word in PostgreSQL.
- It has no foreign keys to or from the other tables.
- Rollback: `DROP TABLE users;` removes every account. No other table depends on it.

---

## Phase I baseline (schema scripts committed 2026-10-03)

| | |
| --- | --- |
| Type | Initial schema and data load |
| Scripts | `dataset/schemas/*.sql` (11 tables) |
| Data | Loaded from `dataset/parquets/` with the ETL pipeline in `scripts/etl_pipeline/` |

Tables:

- **Lookup:** `vehicle_kind`, `fuel_type`, `vehicle_status`
- **Fleet:** `vehicle_type`, `vehicle`, `driver`, `vehicle_assignment`
- **Geospatial:** `location_ping` (Point), `trip` (Points), `road_segment` (LineString), `parking_area` (Polygon), all in SRID 4326

The schema scripts did not change in Phase II. The REST API uses the Phase I tables as they are.
