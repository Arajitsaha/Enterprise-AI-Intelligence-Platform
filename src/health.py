
"""Live check of the AI model backend (local Ollama or configured proxy)."""

import time
import httpx

from src.config import get_setting

_cache = {"at": 0.0, "value": (False, "Not checked")}


def agent_status(max_age: float = 10.0) -> tuple:
    """Return (online, detail)."""

    if time.time() - _cache["at"] < max_age:
        return _cache["value"]

    url = get_setting("OLLAMA_PROXY_URL")
    token = get_setting("OLLAMA_PROXY_TOKEN")
    model = get_setting("OLLAMA_MODEL", "qwen2.5:3b")

    try:
        if url and token:
            # Remote Cloudflare proxy
            response = httpx.get(
                f"{url.rstrip('/')}/api/tags",
                headers={
                    "Authorization": f"Bearer {token}"
                },
                timeout=15.0
            )

            response.raise_for_status()
            data = response.json()

            models = [
                item.get("name", "")
                for item in data.get("models", [])
            ]

            model_available = any(
                name == model or name.startswith(model + ":")
                for name in models
            )

            if model_available:
                value = (True, f"Remote: {model}")
            else:
                value = (True, f"Proxy online; {model} not found")

        else:
            # Local Ollama
            import ollama

            client = ollama.Client(
                host="http://localhost:11434",
                timeout=10
            )

            result = client.list()

            models = [
                item.model for item in result.models
            ]

            model_available = any(
                name == model or name.startswith(model + ":")
                for name in models
            )

            if model_available:
                value = (True, f"Local: {model}")
            else:
                value = (True, f"Ollama online; {model} not installed")

    except httpx.HTTPStatusError as exc:
        value = (
            False,
            f"Proxy HTTP error: {exc.response.status_code}"
        )

    except httpx.TimeoutException:
        value = (False, "Ollama connection timed out")

    except httpx.RequestError as exc:
        value = (
            False,
            f"Connection error: {type(exc).__name__}"
        )

    except Exception as exc:
        value = (
            False,
            f"Backend error: {type(exc).__name__}: {str(exc)[:150]}"
        )

    _cache.update(at=time.time(), value=value)

    return value
