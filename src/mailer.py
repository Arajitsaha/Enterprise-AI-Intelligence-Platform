"""SMTP email delivery for verification and password-reset codes."""
import html
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

from src.config import get_bool, get_setting

log = logging.getLogger(__name__)

APP_NAME = "Enterprise AI Intelligence Platform"

COPY = {
    "verify": ("Verify your email", "Use this code to verify your email address and activate your account."),
    "reset": ("Reset your password", "Use this code to choose a new password for your account."),
}


def is_configured() -> bool:
    return bool(get_setting("SMTP_HOST") and (get_setting("SMTP_FROM") or get_setting("SMTP_USERNAME")))


def _html_body(name: str, heading: str, intro: str, code: str) -> str:
    return f"""<div style="background:#0B1230;padding:32px 12px;font-family:Segoe UI,Arial,sans-serif">
<div style="max-width:480px;margin:auto;background:#111A3E;border:1px solid #27325F;border-radius:16px;overflow:hidden">
<div style="padding:22px 28px;background:linear-gradient(135deg,#8B5CF6,#3B82F6,#22D3EE);color:#fff;font-size:18px;font-weight:700">🧠 {html.escape(APP_NAME)}</div>
<div style="padding:28px;color:#E5E7EB">
<h2 style="margin:0 0 8px;font-size:20px">{html.escape(heading)}</h2>
<p style="margin:0 0 18px;color:#94A3B8">Hi {html.escape(name)}, {html.escape(intro)}</p>
<div style="font-size:34px;letter-spacing:10px;font-weight:800;text-align:center;padding:16px;border-radius:12px;background:#0B1230;color:#22D3EE">{code}</div>
<p style="margin:18px 0 0;color:#94A3B8;font-size:13px">This code expires in 15 minutes. If you didn't request it, you can safely ignore this email.</p>
</div></div></div>"""


def send_code_email(to: str, name: str, purpose: str, code: str) -> None:
    heading, intro = COPY[purpose]
    host = get_setting("SMTP_HOST")
    port = int(get_setting("SMTP_PORT", "587"))
    username = get_setting("SMTP_USERNAME")
    password = get_setting("SMTP_PASSWORD")
    sender = get_setting("SMTP_FROM") or username

    msg = EmailMessage()
    msg["Subject"] = f"{heading} – {APP_NAME}"
    msg["From"] = formataddr((get_setting("SMTP_FROM_NAME", APP_NAME), sender))
    msg["To"] = to
    msg.set_content(f"Hi {name},\n\n{intro}\n\nYour code: {code}\n\nIt expires in 15 minutes. "
                    "If you didn't request this, ignore this email.\n")
    msg.add_alternative(_html_body(name, heading, intro, code), subtype="html")

    context = ssl.create_default_context()
    if get_bool("SMTP_USE_SSL", port == 465):
        with smtplib.SMTP_SSL(host, port, timeout=20, context=context) as smtp:
            if username:
                smtp.login(username, password or "")
            smtp.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=20) as smtp:
            smtp.ehlo()
            if get_bool("SMTP_STARTTLS", True):
                smtp.starttls(context=context)
                smtp.ehlo()
            if username:
                smtp.login(username, password or "")
            smtp.send_message(msg)
