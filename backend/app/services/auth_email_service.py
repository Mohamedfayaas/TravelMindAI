"""Email delivery for account verification and password recovery."""
from __future__ import annotations

import asyncio
import smtplib
from email.message import EmailMessage
from urllib.parse import urlencode

from app.core.config import settings


def _is_local_debug() -> bool:
    return settings.ENVIRONMENT.lower() in {"development", "testing"}


def build_action_url(path: str, token: str) -> str:
    return f"{settings.FRONTEND_BASE_URL.rstrip('/')}{path}?{urlencode({'token': token})}"


def _send_email(recipient: str, subject: str, action_url: str) -> None:
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.SMTP_FROM_EMAIL
    message["To"] = recipient
    message.set_content(
        f"Use the following link to continue. It expires in "
        f"{settings.AUTH_ACTION_TOKEN_EXPIRE_MINUTES} minutes:\n\n{action_url}"
    )

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
        if settings.SMTP_USE_STARTTLS:
            smtp.starttls()
        if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
            smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        smtp.send_message(message)


async def deliver_action_email(
    recipient: str,
    subject: str,
    action_url: str,
) -> str | None:
    """Deliver an action link, exposing it only in non-production environments."""
    smtp_configured = all(
        (settings.SMTP_HOST, settings.SMTP_FROM_EMAIL)
    )
    if not smtp_configured:
        if not _is_local_debug():
            raise RuntimeError("Email delivery is not configured.")
        return action_url

    try:
        await asyncio.to_thread(_send_email, recipient, subject, action_url)
    except (OSError, smtplib.SMTPException) as exc:
        if _is_local_debug():
            return action_url
        raise RuntimeError("Email delivery failed.") from exc
    return None
