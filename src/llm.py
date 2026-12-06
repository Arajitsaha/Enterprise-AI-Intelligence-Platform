
"""One place for all AI model calls.

Provider priority:
1. GroqCloud when GROQ_API_KEY is configured.
2. Google Gemini when GEMINI_API_KEY is configured.
3. Ollama local / secure proxy fallback.
"""

import json
import httpx

from src.config import get_setting

# ---------------- Provider configuration ----------------

GROQ_BASE = "https://api.groq.com/openai/v1"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


def provider() -> str:
    if get_setting("GROQ_API_KEY"):
        return "groq"
    if get_setting("GEMINI_API_KEY"):
        return "gemini"
    return "ollama"


def groq_model() -> str:
    return get_setting("GROQ_MODEL", DEFAULT_GROQ_MODEL)


def gemini_model() -> str:
    return get_setting("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)


# ---------------- GroqCloud ----------------

def _groq_headers() -> dict:
    return {
        "Authorization": f"Bearer {get_setting('GROQ_API_KEY')}",
        "Content-Type": "application/json",
    }


def _groq_body(messages, temperature, max_tokens) -> dict:
    body = {
        "model": groq_model(),
        "messages": messages,
        "temperature": temperature,
        "stream": False,
    }

    if max_tokens:
        body["max_tokens"] = max_tokens

    return body


def _groq_error(r) -> RuntimeError:
    try:
        detail = r.json().get("error", {}).get("message", "")
    except Exception:
        detail = ""

    code = r.status_code

    if code == 401:
        return RuntimeError(
            "Groq rejected the API key. Check GROQ_API_KEY in secrets.toml."
        )

    if code == 403:
        return RuntimeError(
            f"Groq access denied: {detail[:200]}"
        )

    if code == 404:
        return RuntimeError(
            f"Groq model '{groq_model()}' was not found or is unavailable."
        )

    if code == 429:
        return RuntimeError(
            "Groq rate limit or quota reached. Wait and try again."
        )

    return RuntimeError(f"Groq error {code}: {detail[:200]}")


def _groq_chat(messages, temperature, max_tokens) -> str:
    body = _groq_body(messages, temperature, max_tokens)

    r = httpx.post(
        f"{GROQ_BASE}/chat/completions",
        headers=_groq_headers(),
        json=body,
        timeout=httpx.Timeout(120.0, connect=15.0),
    )

    if r.status_code != 200:
        raise _groq_error(r)

    choices = r.json().get("choices", [])
    text = choices[0].get("message", {}).get("content", "") if choices else ""

    if not text or not text.strip():
        raise RuntimeError("Groq returned an empty answer.")

    return text.strip()


def _groq_stream(messages, temperature, max_tokens):
    body = _groq_body(messages, temperature, max_tokens)
    body["stream"] = True

    with httpx.stream(
        "POST",
        f"{GROQ_BASE}/chat/completions",
        headers=_groq_headers(),
        json=body,
        timeout=httpx.Timeout(120.0, connect=15.0),
    ) as r:
        if r.status_code != 200:
            r.read()
            raise _groq_error(r)

        for line in r.iter_lines():
            if not line.startswith("data:"):
                continue

            data = line[5:].strip()

            if data == "[DONE]":
                break

            try:
                payload = json.loads(data)
                choices = payload.get("choices", [])
                if choices:
                    chunk = choices[0].get("delta", {}).get("content", "")
                    if chunk:
                        yield chunk
            except (ValueError, KeyError, TypeError):
                continue


# ---------------- Gemini ----------------

def _gemini_headers() -> dict:
    return {
        "x-goog-api-key": get_setting("GEMINI_API_KEY"),
        "Content-Type": "application/json",
    }


def _gemini_body(messages, temperature, max_tokens) -> dict:
    system = "\n\n".join(
        m["content"] for m in messages if m["role"] == "system"
    )

    contents = [
        {
            "role": "model" if m["role"] == "assistant" else "user",
            "parts": [{"text": m["content"]}],
        }
        for m in messages
        if m["role"] != "system"
    ]

    out_limit = min(max((max_tokens or 1024) * 4, 4096), 8192)

    body = {
        "contents": contents,
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": out_limit,
        },
    }

    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}

    return body


def _gemini_error(r) -> RuntimeError:
    try:
        detail = r.json().get("error", {}).get("message", "")
    except Exception:
        detail = ""

    code = r.status_code

    if code == 429:
        return RuntimeError(
            "Gemini rate limit reached. Wait a minute and try again."
        )

    if code in (400, 403) and (
        "API key" in detail or "API_KEY" in detail or code == 403
    ):
        return RuntimeError("Gemini rejected the API key. Check GEMINI_API_KEY.")

    if code == 404:
        return RuntimeError(
            f"Gemini model '{gemini_model()}' was not found."
        )

    return RuntimeError(f"Gemini error {code}: {detail[:200]}")


def _gemini_text(data: dict) -> str:
    parts = (
        (data.get("candidates") or [{}])[0]
        .get("content", {})
        .get("parts", [])
    )

    return "".join(
        p.get("text", "") for p in parts if not p.get("thought")
    )


def _gemini_chat(messages, temperature, max_tokens) -> str:
    r = httpx.post(
        f"{GEMINI_BASE}/models/{gemini_model()}:generateContent",
        headers=_gemini_headers(),
        json=_gemini_body(messages, temperature, max_tokens),
        timeout=httpx.Timeout(120.0, connect=15.0),
    )

    if r.status_code != 200:
        raise _gemini_error(r)

    text = _gemini_text(r.json())

    if not text.strip():
        raise RuntimeError("Gemini returned an empty answer.")

    return text


def _gemini_stream(messages, temperature, max_tokens):
    with httpx.stream(
        "POST",
        f"{GEMINI_BASE}/models/{gemini_model()}:streamGenerateContent?alt=sse",
        headers=_gemini_headers(),
        json=_gemini_body(messages, temperature, max_tokens),
        timeout=httpx.Timeout(120.0, connect=15.0),
    ) as r:
        if r.status_code != 200:
            r.read()
            raise _gemini_error(r)

        for line in r.iter_lines():
            if line.startswith("data:"):
                try:
                    chunk = _gemini_text(json.loads(line[5:].strip()))
                except ValueError:
                    continue

                if chunk:
                    yield chunk


# ---------------- Ollama fallback ----------------

def _ollama_model() -> str:
    return get_setting("OLLAMA_MODEL", "qwen2.5:3b")


def _proxy():
    url = get_setting("OLLAMA_PROXY_URL")
    token = get_setting("OLLAMA_PROXY_TOKEN")
    return (url, token) if url and token else (None, None)


def _ollama_chat(messages, temperature, max_tokens) -> str:
    options = {"temperature": temperature}

    if max_tokens:
        options["num_predict"] = max_tokens

    url, token = _proxy()

    if url:
        r = httpx.post(
            f"{url.rstrip('/')}/api/chat",
            headers={
                "Authorization": f"Bearer {token}",
                "ngrok-skip-browser-warning": "true",
            },
            json={
                "model": _ollama_model(),
                "messages": messages,
                "stream": False,
                "options": options,
            },
            timeout=httpx.Timeout(600.0, connect=20.0),
        )

        r.raise_for_status()
        return r.json()["message"]["content"]

    import ollama

    return ollama.chat(
        model=_ollama_model(),
        messages=messages,
        options=options,
        keep_alive=get_setting("OLLAMA_KEEP_ALIVE", "30m"),
    )["message"]["content"]


def _ollama_stream(messages, temperature, max_tokens):
    if _proxy()[0]:
        yield _ollama_chat(messages, temperature, max_tokens)
        return

    import ollama

    options = {"temperature": temperature}

    if max_tokens:
        options["num_predict"] = max_tokens

    for part in ollama.chat(
        model=_ollama_model(),
        messages=messages,
        options=options,
        keep_alive=get_setting("OLLAMA_KEEP_ALIVE", "30m"),
        stream=True,
    ):
        yield part["message"]["content"]


# ---------------- Public API ----------------

def chat(messages, temperature: float = 0.2, max_tokens: int | None = None) -> str:
    current_provider = provider()

    if current_provider == "groq":
        return _groq_chat(messages, temperature, max_tokens)

    if current_provider == "gemini":
        return _gemini_chat(messages, temperature, max_tokens)

    return _ollama_chat(messages, temperature, max_tokens)


def chat_stream(messages, temperature: float = 0.2, max_tokens: int | None = None):
    current_provider = provider()

    if current_provider == "groq":
        return _groq_stream(messages, temperature, max_tokens)

    if current_provider == "gemini":
        return _gemini_stream(messages, temperature, max_tokens)

    return _ollama_stream(messages, temperature, max_tokens)


def status() -> tuple:
    """Return (online, detail) for the dashboard AI status card."""

    current_provider = provider()

    if current_provider == "groq":
        try:
            r = httpx.get(
                f"{GROQ_BASE}/models",
                headers=_groq_headers(),
                timeout=8.0,
            )
        except httpx.HTTPError:
            return False, "Cannot reach the Groq API"

        if r.status_code == 200:
            return True, f"GroqCloud · {groq_model()}"

        if r.status_code == 429:
            return True, "GroqCloud (rate limited right now)"

        if r.status_code in (401, 403):
            return False, "Groq rejected the API key"

        if r.status_code == 404:
            return False, f"Groq model '{groq_model()}' not found"

        return False, f"Groq error {r.status_code}"

    if current_provider == "gemini":
        try:
            r = httpx.get(
                f"{GEMINI_BASE}/models/{gemini_model()}",
                headers=_gemini_headers(),
                timeout=8.0,
            )
        except httpx.HTTPError:
            return False, "Cannot reach the Gemini API"

        if r.status_code == 200:
            return True, f"Gemini · {gemini_model()}"

        if r.status_code == 429:
            return True, "Gemini (rate limited right now)"

        if r.status_code in (400, 401, 403):
            return False, "Gemini rejected the API key"

        if r.status_code == 404:
            return False, f"Gemini model '{gemini_model()}' not found"

        return False, f"Gemini error {r.status_code}"

    return None, ""  # Caller checks Ollama/proxy status.
