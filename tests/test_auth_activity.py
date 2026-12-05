import pytest

from src import auth, activity, db


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("AUTH_DEV_SHOW_CODES", "1")
    monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION", "true")
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.setenv("APP_TIMEZONE", "UTC")
    db._initialised.clear()


def _register(email="a@example.com", pw="Passw0rd!"):
    res = auth.register_user("Alice Doe", email, pw, pw)
    return res["dev_code"]


def test_password_hash_roundtrip():
    h = auth.hash_password("Secret123")
    assert h.startswith("scrypt$") and "Secret123" not in h
    assert auth.verify_password("Secret123", h)
    assert not auth.verify_password("secret123", h)


def test_register_validation():
    with pytest.raises(auth.AuthError):
        auth.register_user("A", "bad-email", "Passw0rd!", "Passw0rd!")
    with pytest.raises(auth.AuthError):
        auth.register_user("A", "a@example.com", "short1", "short1")
    with pytest.raises(auth.AuthError):
        auth.register_user("A", "a@example.com", "Passw0rd!", "Different1")
    with pytest.raises(auth.AuthError):
        auth.register_user("A", "a@example.com", "onlyletters", "onlyletters")


def test_full_flow_verify_then_login():
    code = _register()
    with pytest.raises(auth.NotVerifiedError):
        auth.login("a@example.com", "Passw0rd!")
    auth.verify_email("a@example.com", code)
    user = auth.login("A@Example.com", "Passw0rd!")
    assert user["name"] == "Alice Doe"
    with pytest.raises(auth.AuthError):
        auth.register_user("Alice", "a@example.com", "Passw0rd!", "Passw0rd!")  # already registered


def test_wrong_code_attempts_limited():
    code = _register()
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(auth.MAX_CODE_ATTEMPTS):
        with pytest.raises(auth.AuthError):
            auth.verify_email("a@example.com", wrong)
    with pytest.raises(auth.AuthError):  # code burned, even the right one fails now
        auth.verify_email("a@example.com", code)


def test_login_lockout():
    code = _register()
    auth.verify_email("a@example.com", code)
    for _ in range(auth.MAX_LOGIN_FAILS):
        with pytest.raises(auth.AuthError):
            auth.login("a@example.com", "wrong-pass1")
    with pytest.raises(auth.AuthError, match="Try again|locked"):
        auth.login("a@example.com", "Passw0rd!")


def test_unknown_email_generic_error():
    with pytest.raises(auth.AuthError, match="Invalid email or password"):
        auth.login("nobody@example.com", "Whatever1")


def test_password_reset():
    auth.verify_email("a@example.com", _register())
    code = auth.request_password_reset("a@example.com")
    assert code
    auth.reset_password("a@example.com", code, "NewPassw0rd", "NewPassw0rd")
    with pytest.raises(auth.AuthError):
        auth.login("a@example.com", "Passw0rd!")
    assert auth.login("a@example.com", "NewPassw0rd")["email"] == "a@example.com"
    assert auth.request_password_reset("ghost@example.com") is None


def test_no_delivery_configured_blocks_registration(monkeypatch):
    monkeypatch.delenv("AUTH_DEV_SHOW_CODES")
    with pytest.raises(auth.AuthError, match="SMTP"):
        auth.register_user("A", "a@example.com", "Passw0rd!", "Passw0rd!")


def test_smtp_message_built(monkeypatch):
    sent = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout=None): sent["host"] = (host, port)
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def ehlo(self): pass
        def starttls(self, context=None): sent["tls"] = True
        def login(self, u, p): sent["login"] = u
        def send_message(self, msg): sent["msg"] = msg

    monkeypatch.setattr("smtplib.SMTP", FakeSMTP)
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_USERNAME", "bot@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "pw")
    assert _register() is None  # real SMTP configured -> code is NOT returned to the UI
    assert sent["tls"] and sent["login"] == "bot@example.com"
    assert sent["msg"]["To"] == "a@example.com"
    assert "Your code:" in sent["msg"].get_body(("plain",)).get_content()


def test_activity_is_per_user_and_counts_real_events():
    auth.verify_email("a@example.com", _register())
    auth.verify_email("b@example.com", _register("b@example.com"))
    a = auth.login("a@example.com", "Passw0rd!")["id"]
    b = auth.login("b@example.com", "Passw0rd!")["id"]

    activity.log_event(a, activity.MODULE_ASSISTANT, "ingest_pdf", kind="document", doc_type="PDF")
    activity.log_event(a, activity.MODULE_RESUME, "resume_parsed", kind="document", doc_type="PDF")
    activity.log_event(a, activity.MODULE_WORKSPACE, "document_read", kind="document", doc_type="DOCX")
    with activity.track(a, activity.MODULE_ASSISTANT, "rag_question"):
        pass
    with activity.track(a, activity.MODULE_RESUME, "resume_generated"):
        pass
    with pytest.raises(ValueError):
        with activity.track(a, activity.MODULE_WORKSPACE, "workspace_generate"):
            raise ValueError("model down")
    activity.log_event(b, activity.MODULE_ASSISTANT, "rag_question")

    s = activity.summary(a)
    assert (s["documents"], s["queries"], s["resumes"]) == (3, 3, 1)
    assert round(s["success_rate"]) == 67
    assert dict(activity.usage_by_module(a)) == {"Document Assistant": 1, "Resume Studio": 1, "Document Workspace": 1}
    assert dict(activity.document_types(a)) == {"PDF": 2, "DOCX": 1}
    assert sum(n for _, n in activity.daily_activity(a, 14)) == 6
    assert len(activity.daily_activity(a, 14)) == 14
    assert sum(n for _, n in activity.weekly_query_trend(a, 8)) == 3
    assert activity.summary(b)["queries"] == 1 and activity.summary(b)["documents"] == 0
    assert activity.recent_activity(a, 3)[0]["label"] == "Generated a document"
    empty = activity.summary(99)
    assert empty["queries"] == 0 and empty["success_rate"] is None


def test_register_without_verification(monkeypatch):
    monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION", "false")
    monkeypatch.delenv("AUTH_DEV_SHOW_CODES")
    res = auth.register_user("Bob", "bob@example.com", "Passw0rd!", "Passw0rd!")
    assert res["verified"] is True
    assert auth.login("bob@example.com", "Passw0rd!")["name"] == "Bob"
