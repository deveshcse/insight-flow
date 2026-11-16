import logging

import resend
from resend.exceptions import ResendError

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
    params: resend.Emails.SendParams = {
        "from": settings.email_from,
        "to": [to_email],
        "subject": f"Reset your {settings.app_name} password",
        "html": (
            f"<p>We received a request to reset your {settings.app_name} password.</p>"
            f'<p><a href="{reset_url}">Reset password</a></p>'
            f"<p>This link expires in 1 hour. If you did not request this, "
            f"you can ignore this email.</p>"
            f"<p style=\"color:#666;font-size:12px;word-break:break-all;\">{reset_url}</p>"
        ),
    }

    try:
        result = await resend.Emails.send_async(params)
        logger.info(
            "Password reset email sent to %s (id=%s)",
            to_email,
            result.get("id") if isinstance(result, dict) else result,
        )
    except ResendError:
        logger.exception("Resend failed to send password reset email to %s", to_email)
        raise
