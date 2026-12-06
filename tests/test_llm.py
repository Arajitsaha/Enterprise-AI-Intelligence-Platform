import pytest

from src import llm


class FakeResp:
    def __init__(self, status, data):
        self.status_code, self._d = status, data

    def json(self):
        return self._d


def _env(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")


def test_gemini_request_and_parse(monkeypatch):
    _env(monkeypatch)
    seen = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        seen.update(url=url, headers=headers, body=json)
        return FakeResp(200, {"candidates": [{"content": {"parts": [{"text": "Hello "}, {"text": "world"}]}}]})

    monkeypatch.setattr("httpx.post", fake_post)
    out = llm.chat([{"role": "system", "content": "Be brief"}, {"role": "user", "content": "Hi"},
                    {"role": "assistant", "content": "Yo"}, {"role": "user", "content": "Again"}], temperature=0.1, max_tokens=400)
    assert out == "Hello world"
    assert seen["url"].endswith("/models/gemini-test:generateContent")
    assert seen["headers"]["x-goog-api-key"] == "test-key"
    assert seen["body"]["systemInstruction"]["parts"][0]["text"] == "Be brief"
    assert [c["role"] for c in seen["body"]["contents"]] == ["user", "model", "user"]
    assert seen["body"]["generationConfig"]["maxOutputTokens"] >= 1600


def test_gemini_errors_are_readable(monkeypatch):
    _env(monkeypatch)
    for status, text in [(429, "rate limit"), (403, "API key"), (404, "not found")]:
        monkeypatch.setattr("httpx.post", lambda *a, _s=status, **k: FakeResp(_s, {"error": {"message": "x"}}))
        with pytest.raises(RuntimeError, match=text):
            llm.chat([{"role": "user", "content": "Hi"}])


def test_empty_answer_is_an_error(monkeypatch):
    _env(monkeypatch)
    monkeypatch.setattr("httpx.post", lambda *a, **k: FakeResp(200, {"candidates": [{"finishReason": "SAFETY"}]}))
    with pytest.raises(RuntimeError, match="empty"):
        llm.chat([{"role": "user", "content": "Hi"}])


def test_provider_switch(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert llm.provider() == "ollama"
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    assert llm.provider() == "gemini"
