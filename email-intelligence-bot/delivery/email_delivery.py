"""Email delivery module — sends formatted analysis via SMTP."""

import asyncio
import logging
import os
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Any, Optional

import aiosmtplib
from aiosmtplib import SMTPException

from core.security import resolve_required

logger = logging.getLogger(__name__)


class EmailDelivery:
    """Deliver analysis reports via SMTP.

    Required environment variables:
        SMTP_USERNAME   — authenticated sender address.
        SMTP_PASSWORD   — password or app-key for SMTP auth.
        SMTP_SERVER     — SMTP host (e.g. smtp.corporate-domain.ru).
        SMTP_PORT       — SMTP port, default 465 if SSL else 587.

    Optional:
        SMTP_SSL        — "1" / "true" to force SMTP_SSL; otherwise STARTTLS.
    """

    _REQUIRED_ENV = [
        "SMTP_USERNAME",
        "SMTP_PASSWORD",
        "SMTP_SERVER",
    ]

    def __init__(
        self,
        server: Optional[str] = None,
        port: Optional[int] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        sender_name: str = "AI Assistant",
        ssl_enabled: Optional[bool] = None,
        timeout_seconds: int = 30,
    ) -> None:
        self._server = server or resolve_required("SMTP_SERVER")
        self._port = port or self._infer_port(ssl_enabled)
        self._username = username or resolve_required("SMTP_USERNAME")
        self._password = password or resolve_required("SMTP_PASSWORD")
        self._sender_name = sender_name

        if ssl_enabled is None:
            use_ssl = str(os.environ.get("SMTP_SSL", "")).lower() in (
                "1", "true", "yes"
            )
        else:
            use_ssl = ssl_enabled

        self._use_ssl = use_ssl or self._port == 465
        self._timeout = timeout_seconds

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def send(
        self,
        to_address: str,
        subject: str,
        body: str,
        is_html: bool = True,
        attachments: Optional[list[dict[str, str]]] = None,
    ) -> dict[str, Any]:
        """Send a recommendation report via SMTP.

        Args:
            to_address: Recipient email address.
            subject: Email subject line.
            body: Message body (plain text or HTML).
            is_html: Whether ``body`` is HTML content.
            attachments: List of dicts with keys 'filename', 'content',
                'mime_type'.  Content should be base64-encoded string bytes.

        Returns:
            Result dict with 'status' and optionally 'message_id'.
        """
        msg = MIMEMultipart("alternative")
        msg["From"] = f"{self._sender_name} <{self._username}>"
        msg["To"] = to_address
        msg["Subject"] = subject

        content_type = "html" if is_html else "plain"
        msg.attach(MIMEText(body, content_type))

        if attachments:
            from email.mime.base import MIMEBase
            from email import encoders
            import base64

            for att in attachments:
                filename = att.get("filename", "attachment")
                raw_content = base64.b64decode(att["content"])
                mime_type = att.get("mime_type", "application/octet-stream")
                part = MIMEBase(*mime_type.split("/"))
                part.set_payload(raw_content)
                encoders.encode_base64(part)
                part.add_header("Content-Disposition", "attachment", filename=filename)
                msg.attach(part)

        max_retries = 3
        last_exc: Optional[Exception] = None

        for attempt in range(1, max_retries + 1):
            try:
                if self._use_ssl:
                    client = aiosmtplib.SMTP(
                        hostname=self._server,
                        port=self._port,
                        use_tls=True,
                    )
                else:
                    client = aiosmtplib.SMTP(
                        hostname=self._server,
                        port=self._port,
                        use_tls=True,  # STARTTLS
                    )

                async with client:
                    await client.login(self._username, self._password)
                    await client.send_message(msg)

                logger.info(
                    "Email delivery OK to '%s' (attempt %d)",
                    to_address, attempt,
                )
                return {
                    "status": "delivered",
                    "message_id": msg["Message-Id"],
                    "to": to_address,
                }

            except SMTPException as exc:
                last_exc = exc
                retry_delay = 2 ** attempt * 10
                logger.warning(
                    "SMTP error on attempt %d/%d for '%s': %s. "
                    "Retrying in %ds.",
                    attempt, max_retries, to_address, exc, retry_delay,
                )
                await asyncio.sleep(retry_delay)

            except Exception as exc:
                last_exc = exc
                logger.error(
                    "Unexpected error sending email to '%s' on attempt %d/%d: %s",
                    to_address, attempt, max_retries, exc,
                )
                break

        return {
            "status": "failed",
            "error": str(last_exc) if last_exc else "unknown error",
            "attempts": max_retries,
            "to": to_address,
        }


    async def send_bulk(
        self,
        recipients: list[str],
        subject: str,
        body: str,
        is_html: bool = True,
    ) -> list[dict[str, Any]]:
        """Send the same report to multiple recipients concurrently.

        Args:
            recipients: List of email addresses.
            subject: Email subject line.
            body: Message body content.
            is_html: Whether ``body`` is HTML.

        Returns:
            List of per-recipient result dicts.
        """
        tasks = [
            self.send(r, subject, body, is_html) for r in recipients
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        final = []
        for recipient, result in zip(recipients, results):
            if isinstance(result, Exception):
                final.append({
                    "status": "failed",
                    "error": str(result),
                    "to": recipient,
                })
            else:
                final.append(result)
        return final


# ------------------------------------------------------------------
# Private helpers
# ------------------------------------------------------------------


def _infer_port(ssl_enabled: Optional[bool]) -> int:
    """Derive default SMTP port from SSL configuration."""
    env_ssl = str(os.environ.get("SMTP_SSL", "")).lower() in ("1", "true", "yes")
    if ssl_enabled is not None:
        return 465 if ssl_enabled else 587
    return 465 if env_ssl else 587
