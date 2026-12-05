"""Central settings loader: environment variables, a local .env file, then Streamlit secrets."""
import os
from pathlib import Path

_env_loaded = False


def _load_dotenv() -> None:
    global _env_loaded
    if _env_loaded:
        return
    _env_loaded = True
    path = Path(".env")
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def get_setting(name: str, default=None):
    """Return a setting from env/.env first, then st.secrets, else the default."""
    _load_dotenv()
    value = os.getenv(name)
    if value not in (None, ""):
        return value.strip()
    try:
        import streamlit as st
        secret = st.secrets.get(name)
        if secret not in (None, ""):
            return str(secret).strip()
    except Exception:
        pass
    return default


def get_bool(name: str, default: bool = False) -> bool:
    value = get_setting(name)
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}
