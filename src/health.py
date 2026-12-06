
"""Live check of the configured AI model backend."""
import time

import httpx

from src import llm
from src.config import get_setting

_cache = {"at": 0.0, "ttl": 0.0, "value": (False, "Not checked")}


def _check_proxy(url: str, token: str) -> tuple:
    """Probe the Ollama proxy and identify connection errors."""
    try:
        r = httpx.get(
            f"{url.rstrip('/')}/api/tags",
            timeout=8.0,
            headers={
                "Authorization": f"Bearer {token}",
                "ngrok-skip-browser-warning": "true",
            },
        )
    except httpx.TimeoutException:
        return False, "Proxy timed out (is ngrok/proxy running?)"
    except httpx.HTTPError:
        return False, "Cannot reach OLLAMA_PROXY_URL"

    code = r.status_code

    if code == 401:
        return False, "Token mismatch (401): check OLLAMA_PROXY_TOKEN"
    if code == 503:
        return False, "Proxy started without a token (503)"
    if code in (502, 504):
        return False, f"Proxy can't reach Ollama ({code})"
    if code == 404:
        return False, "Tunnel offline or wrong URL (404)"
    if code >= 400:
        return False, f"Proxy error {code}"

    return True, "Remote model"


def agent_status() -> tuple:
    """Return (online, detail). Successes cached 60s, failures 10s."""
    if time.time() - _cache["at"] < _cache["ttl"]:
        return _cache["value"]

    provider = llm.provider()

    # Use the configured shared LLM provider status (Groq/Gemini/Ollama).
    if provider in ("groq", "gemini"):
        value = llm.status()

    # Ollama proxy check when the selected provider is Ollama.
    elif provider == "ollama":
        url = get_setting("OLLAMA_PROXY_URL")
        token = get_setting("OLLAMA_PROXY_TOKEN")

        if url and token:
            value = _check_proxy(url, token)
        else:
            try:
                import ollama

                ollama.Client(timeout=2).list()
                value = (
                    True,
                    get_setting("OLLAMA_MODEL", "qwen2.5:3b"),
                )
            except Exception:
                value = (False, "Local Ollama not running")

    else:
        value = (False, f"Unknown AI provider: {provider}")

    _cache.update(
        at=time.time(),
        ttl=60.0 if value[0] else 10.0,
        value=value,
    )

    return value
