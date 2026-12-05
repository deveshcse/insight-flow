"""Password-reset email via Brevo SMTP (stdlib smtplib)."""

from __future__ import annotations

import asyncio
import logging
import smtplib
from email.message import EmailMessage

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

SMTP_TIMEOUT_SECONDS = 15


class SmtpConfigError(RuntimeError):
    """Raised when required SMTP env vars are missing or empty."""


def _require_smtp_settings(settings: Settings) -> tuple[str, int, str, str, str]:
    missing = [
        name
        for name, value in (
            ("SMTP_HOST", settings.smtp_host),
            ("SMTP_PORT", str(settings.smtp_port) if settings.smtp_port else ""),
            ("SMTP_USER", settings.smtp_user),
            ("SMTP_PASS", settings.smtp_pass),
            ("FROM_EMAIL", settings.from_email),
        )
        if not value
    ]
    if missing:
        raise SmtpConfigError(
            f"Missing required SMTP settings: {', '.join(missing)}"
        )
    return (
        settings.smtp_host,
        settings.smtp_port,
        settings.smtp_user,
        settings.smtp_pass,
        settings.from_email,
    )


def _build_password_reset_message(
    *,
    to_email: str,
    reset_url: str,
    from_email: str,
    app_name: str,
) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = "Reset your password"
    message["From"] = f"{app_name} <{from_email}>"
    message["To"] = to_email

    text_body = (
        f"We received a request to reset your {app_name} password.\n\n"
        f"Reset your password: {reset_url}\n\n"
        "This link expires in 1 hour. If you didn't request this, ignore this email.\n"
    )
    html_body = (
        f"<p>We received a request to reset your {app_name} password.</p>"
        f'<p><a href="{reset_url}">Reset password</a></p>'
        "<p>This link expires in 1 hour. If you didn't request this, "
        "ignore this email.</p>"
        f'<p style="color:#666;font-size:12px;word-break:break-all;">{reset_url}</p>'
    )
    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")
    return message


def _send_via_smtp(
    *,
    message: EmailMessage,
    smtp_host: str,
    smtp_port: int,
    smtp_user: str,
    smtp_pass: str,
) -> None:
    with smtplib.SMTP(smtp_host, smtp_port, timeout=SMTP_TIMEOUT_SECONDS) as smtp:
        smtp.starttls()
        smtp.login(smtp_user, smtp_pass)
        smtp.send_message(message)


def _send_password_reset_email_sync(*, to_email: str, reset_url: str) -> None:
    settings = get_settings()
    smtp_host, smtp_port, smtp_user, smtp_pass, from_email = _require_smtp_settings(
        settings
    )
    message = _build_password_reset_message(
        to_email=to_email,
        reset_url=reset_url,
        from_email=from_email,
        app_name=settings.app_name,
    )
    try:
        _send_via_smtp(
            message=message,
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            smtp_user=smtp_user,
            smtp_pass=smtp_pass,
        )
    except smtplib.SMTPAuthenticationError:
        logger.exception(
            "SMTP auth failed while sending password reset to %s (host=%s)",
            to_email,
            smtp_host,
        )
        raise
    except smtplib.SMTPSenderRefused:
        logger.exception(
            "SMTP refused sender while sending password reset to %s (host=%s)",
            to_email,
            smtp_host,
        )
        raise
    except TimeoutError:
        logger.exception(
            "SMTP timed out while sending password reset to %s (host=%s)",
            to_email,
            smtp_host,
        )
        raise
    except smtplib.SMTPException:
        logger.exception(
            "SMTP error while sending password reset to %s (host=%s)",
            to_email,
            smtp_host,
        )
        raise
    except OSError:
        logger.exception(
            "Network error while sending password reset to %s (host=%s)",
            to_email,
            smtp_host,
        )
        raise

    logger.info("Password reset email sent to %s via SMTP", to_email)


async def send_password_reset_email(*, to_email: str, reset_url: str) -> None:
    """Send password reset mail via Brevo SMTP without blocking the event loop."""
    await asyncio.to_thread(
        _send_password_reset_email_sync,
        to_email=to_email,
        reset_url=reset_url,
    )
