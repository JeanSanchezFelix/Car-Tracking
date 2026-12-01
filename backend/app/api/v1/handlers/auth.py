from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, StrictStr

from backend.app.dao.users import UserDAO, UsernameTaken
from backend.app.utils.security import hash_password, verify_password
from backend.app.utils.timeutil import to_rfc3339
from backend.app.utils.validation import bad_request, clean_text, conflict

# Rules for new accounts. They are written only here, so changing a rule means changing one line.
USERNAME_MIN_LENGTH = 3
USERNAME_MAX_LENGTH = 50
PASSWORD_MIN_LENGTH = 6
PASSWORD_MAX_LENGTH = 128  # the upper limit stops a huge text from being hashed

# Used when the username does not exist, so a login for an unknown user takes as long as a login
# with a wrong password. Otherwise the response time would reveal which usernames exist.
_UNKNOWN_USER_HASH = hash_password("password of a user that does not exist")


# request body: a wrong shape (bad JSON, wrong types, unknown fields) is a 400
class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: StrictStr
    password: StrictStr


class AuthHandler:
    # helpers
    @staticmethod
    def _check_username(username: str, *, new_account: bool) -> str:
        """Trimmed text without control characters. A new account must also have a sensible length."""
        username = clean_text(username, "username", required=True)
        if not username.isprintable():
            raise bad_request("username contains invalid characters.")
        too_short = new_account and len(username) < USERNAME_MIN_LENGTH
        if too_short or len(username) > USERNAME_MAX_LENGTH:
            raise bad_request(
                f"username must be {USERNAME_MIN_LENGTH} to {USERNAME_MAX_LENGTH} characters long."
            )
        return username

    @staticmethod
    def _check_password(password: str, *, new_account: bool) -> str:
        """The password is never trimmed or changed; only its characters and length are checked."""
        if password == "":
            raise bad_request("password is required.")
        try:
            password.encode("utf-8")  # a lone surrogate (e.g. "\ud800") cannot be hashed
        except UnicodeEncodeError:
            raise bad_request("password contains invalid characters.")
        if "\x00" in password:
            raise bad_request("password contains invalid characters.")
        if len(password) > PASSWORD_MAX_LENGTH:
            raise bad_request(f"password must be at most {PASSWORD_MAX_LENGTH} characters long.")
        if new_account:
            if len(password) < PASSWORD_MIN_LENGTH:
                raise bad_request(f"password must be at least {PASSWORD_MIN_LENGTH} characters long.")
            if not password.strip():
                raise bad_request("password must not be only spaces.")
        return password

    @staticmethod
    def _user_response(user: dict) -> dict:
        """Only these fields leave the API. password_hash is never one of them."""
        return {
            "user_id": user["user_id"],
            "username": user["username"],
            "created_at": to_rfc3339(user["created_at"]),
        }

    # endpoints
    def signup(self, sent: dict) -> dict:
        username = self._check_username(sent["username"], new_account=True)
        password = self._check_password(sent["password"], new_account=True)
        password_hash = hash_password(password)  # hashed before the DAO call, so no table lock is held meanwhile
        dao = UserDAO()
        try:
            user = dao.create_user(username, password_hash)
        except UsernameTaken:
            raise conflict("username already exists.")
        return self._user_response(user)

    def login(self, sent: dict) -> dict:
        username = self._check_username(sent["username"], new_account=False)
        password = self._check_password(sent["password"], new_account=False)
        dao = UserDAO()
        user = dao.get_user_by_username(username)
        password_ok = verify_password(password, user["password_hash"] if user else _UNKNOWN_USER_HASH)
        if user is None or not password_ok:
            # The same message for an unknown user and a wrong password.
            raise HTTPException(status_code=401, detail="Invalid username or password.")
        return {"message": "Login successful.", "user_id": user["user_id"], "username": user["username"]}


# routes
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", status_code=201)
def signup(payload: Credentials):
    """Create a new user account. The password is stored only as a salted PBKDF2 hash."""
    return AuthHandler().signup(payload.model_dump())


@router.post("/login")
def login(payload: Credentials):
    """Check a username and password. 401 if they do not match an account."""
    return AuthHandler().login(payload.model_dump())
