"""Authentication: registration, SMTP email verification, login, lockout and password reset.

Passwords are hashed with scrypt. One-time email codes are stored only as HMAC digests,
expire after 15 minutes and are limited to 5 attempts.
"""
import base64
import hashlib
import hmac
import logging
import os
import re
import secrets
from datetime import datetime, timedelta, timezone

from src import mailer
from src.config import get_bool, get_setting
from src.db import connect, init_db

log = logging.getLogger(__name__)

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
CODE_TTL_MIN = 15
MAX_CODE_ATTEMPTS = 5
MAX_LOGIN_FAILS = 5
LOCK_MIN = 15
RESEND_COOLDOWN_S = 60

_N, _R, _P = 2 ** 14, 8, 1
_MAXMEM = 64 * 1024 * 1024


class AuthError(Exception):
    """A user-presentable authentication problem."""


class CooldownError(AuthError):
    """A code was requested too soon after the previous one."""


class NotVerifiedError(AuthError):
    def __init__(self, email: str):
        super().__init__("Please verify your email address before signing in.")
        self.email = email


# ---------- helpers ----------
def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode()


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def validate_password(password: str) -> None:
    if len(password or "") < 8:
        raise AuthError("Password must be at least 8 characters.")
    if len(password) > 128:
        raise AuthError("Password must be 128 characters or fewer.")
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        raise AuthError("Password must include at least one letter and one number.")


# ---------- password hashing ----------
def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, maxmem=_MAXMEM, dklen=32)
    return f"scrypt${_N}${_R}${_P}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, digest = stored.split("$")
        expected = base64.b64decode(digest)
        test = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), n=int(n), r=int(r),
                              p=int(p), maxmem=_MAXMEM, dklen=len(expected))
        return hmac.compare_digest(test, expected)
    except Exception:
        return False


_dummy_hash = None


def _burn_time(password: str) -> None:
    """Spend the same time as a real check so unknown emails aren't distinguishable by speed."""
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = hash_password("dummy-password-1")
    verify_password(password, _dummy_hash)


# ---------- email codes ----------
def _code_hash(user_id: int, purpose: str, code: str) -> str:
    key = (get_setting("APP_SECRET_KEY", "") or "").encode()
    return hmac.new(key, f"{user_id}:{purpose}:{code}".encode(), hashlib.sha256).hexdigest()


def dev_mode() -> bool:
    return get_bool("AUTH_DEV_SHOW_CODES", False)


def require_verification() -> bool:
    """Email-code verification is OFF unless REQUIRE_EMAIL_VERIFICATION=true."""
    return get_bool("REQUIRE_EMAIL_VERIFICATION", False)


def delivery_available() -> bool:
    return mailer.is_configured() or dev_mode()


def _ensure_delivery_possible() -> None:
    if not delivery_available():
        raise AuthError("Email delivery isn't configured on this server yet. "
                        "Ask the administrator to set the SMTP_* settings.")


def _issue_code(conn, user_id: int, purpose: str) -> str:
    row = conn.execute("SELECT created_at FROM auth_codes WHERE user_id=? AND purpose=?",
                       (user_id, purpose)).fetchone()
    if row:
        wait = RESEND_COOLDOWN_S - (_now() - datetime.fromisoformat(row["created_at"])).total_seconds()
        if wait > 0:
            raise CooldownError(f"Please wait {int(wait) + 1}s before requesting another code.")
    code = f"{secrets.randbelow(10 ** 6):06d}"
    conn.execute("DELETE FROM auth_codes WHERE user_id=? AND purpose=?", (user_id, purpose))
    conn.execute(
        "INSERT INTO auth_codes (user_id, purpose, code_hash, expires_at, created_at) VALUES (?,?,?,?,?)",
        (user_id, purpose, _code_hash(user_id, purpose, code),
         _iso(_now() + timedelta(minutes=CODE_TTL_MIN)), _iso(_now())))
    return code


def _issue_and_send(user_id: int, email: str, name: str, purpose: str):
    """Create a code and email it. Returns the code only in local dev mode with no SMTP."""
    _ensure_delivery_possible()
    with connect() as conn:
        code = _issue_code(conn, user_id, purpose)
    if mailer.is_configured():
        try:
            mailer.send_code_email(email, name, purpose, code)
        except Exception:
            log.exception("SMTP delivery failed")
            raise AuthError("We couldn't send the email. Please check the SMTP settings and try again.")
        return None
    return code


def _consume_code(email: str, purpose: str, code: str) -> int:
    """Validate a code; failed attempts are persisted. Returns the user id."""
    code = re.sub(r"\D", "", code or "")
    generic = "Invalid or expired code. Request a new one if needed."
    error, user_id = None, None
    with connect() as conn:
        user = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
        row = None
        if user:
            row = conn.execute("SELECT * FROM auth_codes WHERE user_id=? AND purpose=?",
                               (user["id"], purpose)).fetchone()
        if not user or not row:
            error = generic
        elif datetime.now(timezone.utc) > datetime.fromisoformat(row["expires_at"]):
            conn.execute("DELETE FROM auth_codes WHERE id=?", (row["id"],))
            error = "This code has expired. Please request a new one."
        elif row["attempts"] >= MAX_CODE_ATTEMPTS:
            conn.execute("DELETE FROM auth_codes WHERE id=?", (row["id"],))
            error = "Too many incorrect attempts. Please request a new code."
        elif not hmac.compare_digest(row["code_hash"], _code_hash(user["id"], purpose, code)):
            attempts = row["attempts"] + 1
            if attempts >= MAX_CODE_ATTEMPTS:
                conn.execute("DELETE FROM auth_codes WHERE id=?", (row["id"],))
                error = "Too many incorrect attempts. Please request a new code."
            else:
                conn.execute("UPDATE auth_codes SET attempts=? WHERE id=?", (attempts, row["id"]))
                error = f"Incorrect code. {MAX_CODE_ATTEMPTS - attempts} attempt(s) left."
        else:
            conn.execute("DELETE FROM auth_codes WHERE id=?", (row["id"],))
            user_id = user["id"]
    if error:
        raise AuthError(error)
    return user_id


# ---------- public API ----------
def register_user(name: str, email: str, password: str, confirm: str) -> dict:
    init_db()
    name = (name or "").strip()
    email = normalize_email(email)
    if not name:
        raise AuthError("Please enter your name.")
    if len(name) > 80:
        raise AuthError("Name is too long.")
    if not EMAIL_RE.match(email):
        raise AuthError("Please enter a valid email address.")
    validate_password(password)
    if password != confirm:
        raise AuthError("Passwords do not match.")
    verify_needed = require_verification()
    if verify_needed:
        _ensure_delivery_possible()

    with connect() as conn:
        row = conn.execute("SELECT id, is_verified FROM users WHERE email=?", (email,)).fetchone()
        if row and row["is_verified"]:
            raise AuthError("An account with this email already exists. Please sign in.")
        pw_hash = hash_password(password)
        if row:  # unverified earlier attempt: let them retry with new details
            user_id = row["id"]
            conn.execute("UPDATE users SET name=?, password_hash=?, is_verified=? WHERE id=?",
                         (name, pw_hash, 0 if verify_needed else 1, user_id))
        else:
            cur = conn.execute(
                "INSERT INTO users (email, name, password_hash, is_verified, created_at) VALUES (?,?,?,?,?)",
                (email, name, pw_hash, 0 if verify_needed else 1, _iso(_now())))
            user_id = cur.lastrowid
    if not verify_needed:
        return {"email": email, "dev_code": None, "verified": True}
    return {"email": email, "dev_code": _issue_and_send(user_id, email, name, "verify"), "verified": False}


def verify_email(email: str, code: str) -> None:
    init_db()
    email = normalize_email(email)
    user_id = _consume_code(email, "verify", code)
    with connect() as conn:
        conn.execute("UPDATE users SET is_verified=1 WHERE id=?", (user_id,))


def resend_verification(email: str):
    init_db()
    email = normalize_email(email)
    with connect() as conn:
        user = conn.execute("SELECT id, name, is_verified FROM users WHERE email=?", (email,)).fetchone()
    if not user or user["is_verified"]:
        return None
    return _issue_and_send(user["id"], email, user["name"], "verify")


def login(email: str, password: str) -> dict:
    init_db()
    email = normalize_email(email)
    error, result, unverified = None, None, False
    with connect() as conn:
        user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if not user:
            _burn_time(password or "")
            error = "Invalid email or password."
        elif user["locked_until"] and _now() < datetime.fromisoformat(user["locked_until"]):
            mins = int((datetime.fromisoformat(user["locked_until"]) - _now()).total_seconds() // 60) + 1
            error = f"Too many failed attempts. Try again in about {mins} minute(s)."
        elif not verify_password(password or "", user["password_hash"]):
            fails = user["failed_attempts"] + 1
            if fails >= MAX_LOGIN_FAILS:
                conn.execute("UPDATE users SET failed_attempts=0, locked_until=? WHERE id=?",
                             (_iso(_now() + timedelta(minutes=LOCK_MIN)), user["id"]))
                error = f"Too many failed attempts. Sign-in is locked for {LOCK_MIN} minutes."
            else:
                conn.execute("UPDATE users SET failed_attempts=? WHERE id=?", (fails, user["id"]))
                error = "Invalid email or password."
        elif not user["is_verified"] and require_verification():
            unverified = True
        else:
            conn.execute("UPDATE users SET failed_attempts=0, locked_until=NULL, last_login_at=? WHERE id=?",
                         (_iso(_now()), user["id"]))
            result = {"id": user["id"], "email": user["email"], "name": user["name"]}
    if error:
        raise AuthError(error)
    if unverified:
        raise NotVerifiedError(email)
    return result


def request_password_reset(email: str):
    """Always behaves the same whether or not the account exists (no account enumeration)."""
    init_db()
    email = normalize_email(email)
    if not EMAIL_RE.match(email):
        raise AuthError("Please enter a valid email address.")
    _ensure_delivery_possible()
    with connect() as conn:
        user = conn.execute("SELECT id, name FROM users WHERE email=?", (email,)).fetchone()
    if not user:
        return None
    try:
        return _issue_and_send(user["id"], email, user["name"], "reset")
    except CooldownError:
        return None


def reset_password(email: str, code: str, password: str, confirm: str) -> None:
    init_db()
    email = normalize_email(email)
    validate_password(password)
    if password != confirm:
        raise AuthError("Passwords do not match.")
    user_id = _consume_code(email, "reset", code)
    with connect() as conn:
        conn.execute("UPDATE users SET password_hash=?, failed_attempts=0, locked_until=NULL, is_verified=1 "
                     "WHERE id=?", (hash_password(password), user_id))
