"""SQLite storage for user accounts, one-time email codes and per-user activity."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from src.config import get_setting

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    email            TEXT NOT NULL UNIQUE COLLATE NOCASE,
    name             TEXT NOT NULL,
    password_hash    TEXT NOT NULL,
    is_verified      INTEGER NOT NULL DEFAULT 0,
    failed_attempts  INTEGER NOT NULL DEFAULT 0,
    locked_until     TEXT,
    created_at       TEXT NOT NULL,
    last_login_at    TEXT
);
CREATE TABLE IF NOT EXISTS auth_codes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    purpose     TEXT NOT NULL,
    code_hash   TEXT NOT NULL,
    expires_at  TEXT NOT NULL,
    attempts    INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_codes_user ON auth_codes(user_id, purpose);
CREATE TABLE IF NOT EXISTS activity (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    ts           TEXT NOT NULL,
    module       TEXT NOT NULL,
    action       TEXT NOT NULL,
    kind         TEXT NOT NULL,
    doc_type     TEXT,
    status       TEXT NOT NULL DEFAULT 'ok',
    duration_ms  INTEGER,
    detail       TEXT
);
CREATE INDEX IF NOT EXISTS idx_activity_user_ts ON activity(user_id, ts);
"""

_initialised: set = set()


def db_path() -> str:
    return get_setting("APP_DB_PATH", "data/app.db")


@contextmanager
def connect():
    path = Path(db_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    path = db_path()
    if path in _initialised:
        return
    with connect() as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(SCHEMA)
    _initialised.add(path)
