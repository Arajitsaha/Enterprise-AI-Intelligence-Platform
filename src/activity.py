"""Per-user activity tracking and the analytics queries behind the dashboard.

Event kinds:
  ai_query  - one call to the AI model (RAG question, resume tailoring, document generation)
  document  - one file processed (PDF indexed, resume parsed, workspace source/example read)
"""
import logging
import time
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.config import get_setting
from src.db import connect, init_db

log = logging.getLogger(__name__)

MODULE_ASSISTANT = "Document Assistant"
MODULE_RESUME = "Resume Studio"
MODULE_WORKSPACE = "Document Workspace"

ACTION_LABELS = {
    "ingest_pdf": "Indexed a PDF",
    "rag_question": "Asked a document question",
    "resume_parsed": "Processed a resume",
    "resume_generated": "Generated a tailored resume",
    "workspace_rag": "Asked indexed documents",
    "document_read": "Processed a document",
    "workspace_generate": "Generated a document",
}


def app_tz():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(get_setting("APP_TIMEZONE", "UTC"))
    except Exception:
        return timezone.utc


def doc_type_of(filename: str) -> str:
    return (Path(filename).suffix.lstrip(".") or "other").upper()


def log_event(user_id, module, action, kind="ai_query", doc_type=None, status="ok",
              duration_ms=None, detail=None) -> None:
    """Record an event. Analytics must never break the app, so errors are only logged."""
    try:
        init_db()
        with connect() as conn:
            conn.execute(
                "INSERT INTO activity (user_id, ts, module, action, kind, doc_type, status, duration_ms, detail) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (user_id, datetime.now(timezone.utc).isoformat(timespec="seconds"), module, action, kind,
                 doc_type, status, duration_ms, (detail or None)))
    except Exception:
        log.exception("Could not log activity")


@contextmanager
def track(user_id, module, action, kind="ai_query", doc_type=None, detail=None):
    """Time a block and log it as ok/error (the exception, if any, is re-raised)."""
    start, status = time.perf_counter(), "ok"
    try:
        yield
    except Exception:
        status = "error"
        raise
    finally:
        log_event(user_id, module, action, kind, doc_type, status,
                  int((time.perf_counter() - start) * 1000), detail)


# ---------- analytics ----------
def summary(user_id) -> dict:
    init_db()
    with connect() as conn:
        row = conn.execute(
            """SELECT
                 COALESCE(SUM(CASE WHEN kind='document' AND status='ok' THEN 1 ELSE 0 END), 0) AS docs,
                 COALESCE(SUM(CASE WHEN kind='ai_query' THEN 1 ELSE 0 END), 0) AS queries,
                 COALESCE(SUM(CASE WHEN kind='ai_query' AND status='ok' THEN 1 ELSE 0 END), 0) AS ok_queries,
                 COALESCE(SUM(CASE WHEN action='resume_generated' AND status='ok' THEN 1 ELSE 0 END), 0) AS resumes,
                 AVG(CASE WHEN kind='ai_query' AND status='ok' THEN duration_ms END) AS avg_ms,
                 MAX(CASE WHEN kind='ai_query' THEN ts END) AS last_ts
               FROM activity WHERE user_id=?""", (user_id,)).fetchone()
    queries = int(row["queries"])
    return {
        "documents": int(row["docs"]), "queries": queries, "resumes": int(row["resumes"]),
        "success_rate": (int(row["ok_queries"]) / queries * 100) if queries else None,
        "avg_seconds": (float(row["avg_ms"]) / 1000) if row["avg_ms"] else None,
        "last_used": row["last_ts"],
    }


def usage_by_module(user_id) -> list:
    init_db()
    with connect() as conn:
        rows = conn.execute("SELECT module, COUNT(*) AS n FROM activity WHERE user_id=? AND kind='ai_query' "
                            "GROUP BY module ORDER BY n DESC", (user_id,)).fetchall()
    return [(r["module"], r["n"]) for r in rows]


def document_types(user_id) -> list:
    init_db()
    with connect() as conn:
        rows = conn.execute("SELECT COALESCE(doc_type,'OTHER') AS t, COUNT(*) AS n FROM activity "
                            "WHERE user_id=? AND kind='document' AND status='ok' GROUP BY t ORDER BY n DESC",
                            (user_id,)).fetchall()
    return [(r["t"], r["n"]) for r in rows]


def _timestamps(user_id, since: datetime, kind=None) -> list:
    init_db()
    sql, args = "SELECT ts FROM activity WHERE user_id=? AND ts>=?", [user_id, since.isoformat(timespec="seconds")]
    if kind:
        sql += " AND kind=?"
        args.append(kind)
    with connect() as conn:
        rows = conn.execute(sql, args).fetchall()
    tz = app_tz()
    return [datetime.fromisoformat(r["ts"]).astimezone(tz) for r in rows]


def daily_activity(user_id, days=14) -> list:
    """[(date, count)] for the last `days` local days, zero-filled. Counts every event."""
    tz = app_tz()
    today = datetime.now(tz).date()
    start = today - timedelta(days=days - 1)
    since = datetime.now(timezone.utc) - timedelta(days=days + 1)
    counts = Counter(t.date() for t in _timestamps(user_id, since))
    return [(start + timedelta(days=i), counts.get(start + timedelta(days=i), 0)) for i in range(days)]


def weekly_query_trend(user_id, weeks=8) -> list:
    """[(week_start_monday, ai_query_count)] for the last `weeks` weeks, zero-filled."""
    tz = app_tz()
    today = datetime.now(tz).date()
    this_monday = today - timedelta(days=today.weekday())
    first = this_monday - timedelta(weeks=weeks - 1)
    since = datetime.now(timezone.utc) - timedelta(weeks=weeks + 1)
    counts = Counter((t.date() - timedelta(days=t.date().weekday())) for t in _timestamps(user_id, since, "ai_query"))
    return [(first + timedelta(weeks=i), counts.get(first + timedelta(weeks=i), 0)) for i in range(weeks)]


def recent_activity(user_id, limit=8) -> list:
    init_db()
    with connect() as conn:
        rows = conn.execute("SELECT ts, module, action, kind, doc_type, status, detail FROM activity "
                            "WHERE user_id=? ORDER BY id DESC LIMIT ?", (user_id, limit)).fetchall()
    return [dict(r) | {"label": ACTION_LABELS.get(r["action"], r["action"].replace("_", " ").capitalize())}
            for r in rows]


def time_ago(ts: str) -> str:
    seconds = (datetime.now(timezone.utc) - datetime.fromisoformat(ts)).total_seconds()
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{int(seconds // 60)} min ago"
    if seconds < 86400:
        return f"{int(seconds // 3600)} h ago"
    return f"{int(seconds // 86400)} d ago"
