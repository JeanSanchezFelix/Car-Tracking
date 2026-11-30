from typing import Any

from backend.app.dao.connection import cursor


class UsernameTaken(Exception):
    """username already belongs to another user."""


class UserDAO:
    _COLUMNS = "user_id, username, password_hash, created_at"

    def create_user(self, username: str, password_hash: str) -> dict[str, Any]:
        """Inserts with user_id = MAX + 1 and returns the stored row. Raises UsernameTaken."""
        with cursor() as cur:
            # The table has no identity or sequence for user_id, so the DAO picks the id itself.
            # The lock keeps two sign-ups from getting the same id or the same username; it is
            # released when this transaction ends.
            cur.execute("LOCK TABLE users IN EXCLUSIVE MODE")
            cur.execute("SELECT 1 FROM users WHERE username = %s", (username,))
            if cur.fetchone() is not None:
                raise UsernameTaken()
            cur.execute("SELECT COALESCE(MAX(user_id), 0) + 1 AS user_id FROM users")
            user_id = cur.fetchone()["user_id"]
            cur.execute(
                f"""
                INSERT INTO users (user_id, username, password_hash, created_at)
                VALUES (%s, %s, %s, date_trunc('second', now() AT TIME ZONE 'UTC'))
                RETURNING {self._COLUMNS}
                """,
                (user_id, username, password_hash),
            )
            return dict(cur.fetchone())

    def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        """The stored row (including password_hash, for checking a login) or None."""
        with cursor() as cur:
            cur.execute(f"SELECT {self._COLUMNS} FROM users WHERE username = %s", (username,))
            row = cur.fetchone()
            return dict(row) if row else None
