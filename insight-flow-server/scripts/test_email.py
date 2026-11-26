"""Send a one-off test email via Brevo SMTP.

Usage (from insight-flow-server/):
  uv run python scripts/test_email.py you@example.com
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv

SERVER_ROOT = Path(__file__).resolve().parents[1]
if str(SERVER_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVER_ROOT))

load_dotenv(SERVER_ROOT / ".env")

from app.core.config import get_settings  # noqa: E402
from app.services.email_service import send_password_reset_email  # noqa: E402


async def _run(to_email: str) -> None:
    settings = get_settings()
    reset_url = f"{settings.password_reset_url_base}?token=test-token-not-real"
    await send_password_reset_email(to_email=to_email, reset_url=reset_url)
    print(f"Test email sent to {to_email}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Send a Brevo SMTP test email")
    parser.add_argument("to_email", help="Recipient address")
    args = parser.parse_args()
    asyncio.run(_run(args.to_email))


if __name__ == "__main__":
    main()
