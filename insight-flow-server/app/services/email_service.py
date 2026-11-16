import logging

import resend

from app.core.config import get_settings

logger = logging.getLogger(__name__)


async def send_password_reset_email(*, to_email: str, reset_url: str) -> None:
    """Send password reset mail via Resend, or log the link in development."""
    settings = get_settings()

    if not settings.resend_api_key or not settings.email_from:
        logger.warning(
            "Resend not configured; password reset link for %s: %s",
            to_email,
            reset_url,
        )
        return

    resend.api_key = settings.resend_api_key
    resend.Emails.send(
        {
            "from": settings.email_from,
            "to": [to_email],
            "subject": f"Reset your {settings.app_name} password",
            "html": (
                f"<p>Click the link below to reset your password:</p>"
                f'<p><a href="{reset_url}">{reset_url}</a></p>'
                f"<p>If you did not request this, you can ignore this email.</p>"
            ),
        }
    )
