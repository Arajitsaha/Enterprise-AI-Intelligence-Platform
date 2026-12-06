"""Storage for accounts, one-time email codes and per-user activity.

Uses SQLite (data/app.db) by default. If DATABASE_URL points to Postgres (e.g. Neon), uses that instead,
so data survives restarts on hosts with a temporary disk such as Streamlit Cloud.
"""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from src.config import get_setting

SQLITE_SCHEMA = """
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

PG_SCHEMA = [
    """CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL, password_hash TEXT NOT NULL,
        is_verified INTEGER NOT NULL DEFAULT 0, failed_attempts INTEGER NOT NULL DEFAULT 0,
        locked_until TEXT, created_at TEXT NOT NULL, last_login_at TEXT)""",
    """CREATE TABLE IF NOT EXISTS auth_codes (
        id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        purpose TEXT NOT NULL, code_hash TEXT NOT NULL, expires_at TEXT NOT NULL,
        attempts INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS idx_codes_user ON auth_codes(user_id, purpose)",
    """CREATE TABLE IF NOT EXISTS activity (
        id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        ts TEXT NOT NULL, module TEXT NOT NULL, action TEXT NOT NULL, kind TEXT NOT NULL, doc_type TEXT,
        status TEXT NOT NULL DEFAULT 'ok', duration_ms INTEGER, detail TEXT)""",
    "CREATE INDEX IF NOT EXISTS idx_activity_user_ts ON activity(user_id, ts)",
]

_initialised: set = set()
_pool = None


def database_url():
    return get_setting("DATABASE_URL")


def is_postgres() -> bool:
    url = database_url()
    return bool(url) and url.startswith(("postgres://", "postgresql://"))


def db_path() -> str:
    return get_setting("APP_DB_PATH", "data/app.db")


class Conn:
    """Tiny wrapper so the rest of the code uses one API (`?` placeholders) for both databases."""

    def __init__(self, raw, pg: bool):
        self.raw, self.pg = raw, pg

    def execute(self, sql: str, args=()):
        if self.pg:
            cur = self.raw.cursor()
            cur.execute(sql.replace("?", "%s"), tuple(args))
            return cur
        return self.raw.execute(sql, tuple(args))

    def insert_id(self, sql: str, args=()) -> int:
        if self.pg:
            return self.execute(sql + " RETURNING id", args).fetchone()["id"]
        return self.execute(sql, args).lastrowid


def _get_pool():
    global _pool
    if _pool is None:
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool
        _pool = ConnectionPool(database_url(), min_size=1, max_size=5, open=True,
                               kwargs={"row_factory": dict_row},
                               check=ConnectionPool.check_connection)
    return _pool


@contextmanager
def connect():
    if is_postgres():
        with _get_pool().connection() as raw:  # commits on success, rolls back on error
            yield Conn(raw, True)
        return
    path = Path(db_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = sqlite3.connect(path, timeout=15)
    raw.row_factory = sqlite3.Row
    raw.execute("PRAGMA foreign_keys=ON")
    try:
        yield Conn(raw, False)
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()


def init_db() -> None:
    key = database_url() if is_postgres() else db_path()
    if key in _initialised:
        return
    if is_postgres():
        with connect() as conn:
            for stmt in PG_SCHEMA:
                conn.execute(stmt)
    else:
        with connect() as conn:
            conn.raw.execute("PRAGMA journal_mode=WAL")
            conn.raw.executescript(SQLITE_SCHEMA)
    _initialised.add(key)
