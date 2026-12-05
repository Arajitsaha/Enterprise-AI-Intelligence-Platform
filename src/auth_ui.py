"""Streamlit screens for sign in, registration, email verification and password reset."""
import html
import time

import streamlit as st

from src import auth

SESSION_KEY, SESSION_TTL = "auth_user", 8 * 3600


def stretch(fn):
    """Full-width kwargs that work on both old and new Streamlit versions."""
    import inspect
    return {"width": "stretch"} if "width" in inspect.signature(fn).parameters else {"use_container_width": True}


def current_user():
    user = st.session_state.get(SESSION_KEY)
    if user and time.time() - user["login_at"] > SESSION_TTL:
        logout()
        return None
    return user


def login_session(user: dict) -> None:
    st.session_state.clear()
    st.session_state[SESSION_KEY] = {**user, "login_at": time.time()}


def logout() -> None:
    st.session_state.clear()


def _go(view, **state):
    st.session_state["auth_view"] = view
    st.session_state.update(state)


def _flash():
    msg = st.session_state.pop("auth_flash", None)
    if msg:
        st.success(msg)


def _dev_banner():
    code = st.session_state.get("auth_dev_code")
    if code:
        st.warning(f"DEV MODE – SMTP is not configured, so no email was sent. Your code is **{code}**.")


def _login():
    st.markdown("### Welcome back")
    st.caption("Sign in to your workspace")
    _flash()
    with st.form("login_form"):
        email = st.text_input("Email", placeholder="you@company.com")
        password = st.text_input("Password", type="password", placeholder="••••••••")
        submit = st.form_submit_button("Sign in", type="primary", **stretch(st.form_submit_button))
    if submit:
        try:
            login_session(auth.login(email, password))
            st.rerun()
        except auth.NotVerifiedError as exc:
            _go("verify", auth_email=exc.email, auth_flash="Please verify your email first. Enter your code or resend it.")
            st.rerun()
        except auth.AuthError as exc:
            st.error(str(exc))
    if auth.delivery_available():
        c1, c2 = st.columns(2)
        c1.button("Forgot password?", on_click=_go, args=("forgot",), **stretch(st.button))
        c2.button("Create account", on_click=_go, args=("register",), **stretch(st.button))
    else:  # password reset needs email, so hide it until SMTP is configured
        st.button("Create account", on_click=_go, args=("register",), **stretch(st.button))


def _register():
    st.markdown("### Create your account")
    st.caption("We'll email a 6-digit code to verify your address" if auth.require_verification() else "Just your name, email and a password")
    with st.form("register_form"):
        name = st.text_input("Full name")
        email = st.text_input("Email", placeholder="you@company.com")
        password = st.text_input("Password", type="password", help="8+ characters with a letter and a number")
        confirm = st.text_input("Confirm password", type="password")
        submit = st.form_submit_button("Create account", type="primary", **stretch(st.form_submit_button))
    if submit:
        try:
            res = auth.register_user(name, email, password, confirm)
            if res.get("verified"):
                _go("login", auth_flash="Account created. Please sign in.")
                st.rerun()
            _go("verify", auth_email=res["email"], auth_dev_code=res["dev_code"],
                auth_flash="Account created. Enter the code we emailed you.")
            st.rerun()
        except auth.AuthError as exc:
            st.error(str(exc))
    st.button("← Back to sign in", on_click=_go, args=("login",))


def _verify():
    email = st.session_state.get("auth_email", "")
    st.markdown("### Verify your email")
    st.caption(f"Enter the 6-digit code sent to {email}")
    _flash()
    _dev_banner()
    with st.form("verify_form"):
        code = st.text_input("Verification code", max_chars=6, placeholder="123456")
        submit = st.form_submit_button("Verify email", type="primary", **stretch(st.form_submit_button))
    if submit:
        try:
            auth.verify_email(email, code)
            _go("login", auth_flash="Email verified! You can now sign in.", auth_dev_code=None)
            st.rerun()
        except auth.AuthError as exc:
            st.error(str(exc))
    c1, c2 = st.columns(2)
    if c1.button("Resend code", **stretch(st.button)):
        try:
            st.session_state["auth_dev_code"] = auth.resend_verification(email)
            st.session_state["auth_flash"] = "A new code has been sent."
            st.rerun()
        except auth.AuthError as exc:
            st.error(str(exc))
    c2.button("Back to sign in", on_click=_go, args=("login",), **stretch(st.button))


def _forgot():
    st.markdown("### Reset your password")
    st.caption("We'll email you a code if the account exists")
    with st.form("forgot_form"):
        email = st.text_input("Email", placeholder="you@company.com")
        submit = st.form_submit_button("Send reset code", type="primary", **stretch(st.form_submit_button))
    if submit:
        try:
            dev = auth.request_password_reset(email)
            _go("reset", auth_email=email.strip().lower(), auth_dev_code=dev,
                auth_flash="If an account exists for that email, a reset code is on its way.")
            st.rerun()
        except auth.AuthError as exc:
            st.error(str(exc))
    st.button("← Back to sign in", on_click=_go, args=("login",))


def _reset():
    st.markdown("### Choose a new password")
    _flash()
    _dev_banner()
    with st.form("reset_form"):
        code = st.text_input("Reset code", max_chars=6)
        password = st.text_input("New password", type="password")
        confirm = st.text_input("Confirm new password", type="password")
        submit = st.form_submit_button("Update password", type="primary", **stretch(st.form_submit_button))
    if submit:
        try:
            auth.reset_password(st.session_state.get("auth_email", ""), code, password, confirm)
            _go("login", auth_flash="Password updated. Please sign in.", auth_dev_code=None)
            st.rerun()
        except auth.AuthError as exc:
            st.error(str(exc))
    st.button("← Back to sign in", on_click=_go, args=("login",))


def render_auth_screen() -> None:
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        st.markdown("""
<div class="auth-hero">
  <div class="brand-badge">🧠</div>
  <h1>Enterprise AI<br><span>Intelligence Platform</span></h1>
  <p>One secure workspace for document intelligence, AI content creation and resume optimization.</p>
  <ul>
    <li>📚 Ask grounded questions about your PDFs</li>
    <li>📝 Tailor resumes to any job description</li>
    <li>📄 Create and export documents with AI</li>
    <li>🔒 Your documents and activity stay private to your account</li>
  </ul>
</div>""", unsafe_allow_html=True)
    with right:
        with st.container(key="card_auth"):
            {"login": _login, "register": _register, "verify": _verify,
             "forgot": _forgot, "reset": _reset}.get(st.session_state.get("auth_view", "login"), _login)()
