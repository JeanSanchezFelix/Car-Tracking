"""Password hashing with the Python standard library only (no extra dependency).

A stored hash is a single text value:  pbkdf2_sha256$<iterations>$<salt>$<hash>
The iteration count and the random salt are stored with the hash, so the cost can be raised later
without breaking the passwords that are already stored.
"""

import hashlib
import hmac
import secrets

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 200_000  


def _derive(password: str, salt: str, iterations: int) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations).hex()


def hash_password(password: str) -> str:
    """Return the text to store in users.password_hash. A new random salt is used every time."""
    salt = secrets.token_hex(16)
    return f"{ALGORITHM}${ITERATIONS}${salt}${_derive(password, salt, ITERATIONS)}"


def verify_password(password: str, stored_hash: str) -> bool:
    """True if `password` matches a hash made by hash_password. Never raises on a damaged hash."""
    try:
        algorithm, iterations, salt, expected = stored_hash.split("$")
        iterations = int(iterations)
    except ValueError:
        return False
    if algorithm != ALGORITHM or iterations < 1:
        return False
    # compare_digest takes the same time whether the first or the last character differs
    return hmac.compare_digest(_derive(password, salt, iterations), expected)
