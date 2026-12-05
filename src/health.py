"""Live check of the AI model backend (local Ollama or the configured proxy)."""
import time

import httpx

from src.config import get_setting

_cache = {"at": 0.0, "value": (False, "Not checked")}


def agent_status(max_age: float = 60.0) -> tuple:
    """Return (online, detail). Cached briefly so dashboard reruns stay fast."""
    if time.time() - _cache["at"] < max_age:
        return _cache["value"]
    url, token = get_setting("OLLAMA_PROXY_URL"), get_setting("OLLAMA_PROXY_TOKEN")
    try:
        if url and token:
            r = httpx.get(f"{url.rstrip('/')}/api/tags", headers={"Authorization": f"Bearer {token}", "ngrok-skip-browser-warning": "true"}, timeout=1.5)
            r.raise_for_status()
            value = (True, "Remote model")
        else:
            import ollama
            ollama.Client(timeout=1.5).list()
            value = (True, get_setting("OLLAMA_MODEL", "qwen2.5:3b"))
    except Exception:
        value = (False, "Model backend unreachable")
    _cache.update(at=time.time(), value=value)
    return value
