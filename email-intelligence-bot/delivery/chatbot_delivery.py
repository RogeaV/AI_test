"""ChatBot delivery module — sends recommendations via Express Bot webhook."""

import asyncio
import logging
from typing import Any, Optional

import aiohttp
from aiohttp import ClientConnectorError, ClientResponseError, ServerTimeoutError

from core.security import resolve_required

logger = logging.getLogger(__name__)


class ChatbotDelivery:
    """Deliver formatted analysis results to an Express Bot webhook.

    All secrets are read from ``os.environ`` — never hardcoded.
    Required variables:
        EXPRESS_BOT_TOKEN  — authentication token for the bot webhook.
        EXPRESS_BOT_WEBHOOK_URL  — target webhook URL.
    """

    _REQUIRED_ENV = [
        "EXPRESS_BOT_TOKEN",
        "EXPRESS_BOT_WEBHOOK_URL",
    ]

    def __init__(
        self,
        token: Optional[str] = None,
        webhook_url: Optional[str] = None,
        timeout_seconds: int = 15,
    ) -> None:
        self._timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self._token = token or resolve_required("EXPRESS_BOT_TOKEN")
        self._webhook_url = webhook_url or resolve_required(
            "EXPRESS_BOT_WEBHOOK_URL"
        )

    async def send(
        self,
        content: str,
        title: Optional[str] = None,
        priority: str = "normal",
    ) -> dict[str, Any]:
        """Post a recommendation to the Express Bot webhook.

        Args:
            content: Formatted message body (Markdown or plain text).
            title: Optional short heading shown in the bot UI.
            priority: Message priority level — "high", "normal", "low".

        Returns:
            Response dict with 'status' and optionally 'message_id'.

        Raises:
            EnvironmentError: If required env vars are missing.
            DeliveryError: On HTTP / network failure.
        """
        payload = {
            "token": self._token,
            "channel": "ai-assistant",
            "priority": priority,
            "content": content,
        }
        if title:
            payload["title"] = title

        max_retries = 3
        last_exc: Optional[Exception] = None

        for attempt in range(1, max_retries + 1):
            try:
                async with aiohttp.ClientSession(timeout=self._timeout) as session:
                    async with session.post(
                        self._webhook_url,
                        json=payload,
                        headers={"Content-Type": "application/json"},
                    ) as resp:
                        response_data = await resp.json()

                        if 200 <= resp.status < 300:
                            logger.info(
                                "ChatBot delivery OK (attempt %d): status=%d",
                                attempt, resp.status,
                            )
                            return {
                                "status": "delivered",
                                "message_id": response_data.get("message_id"),
                                "http_status": resp.status,
                            }

                        logger.warning(
                            "ChatBot webhook returned %d: %s (attempt %d)",
                            resp.status, response_data, attempt,
                        )

            except (ClientConnectorError, ServerTimeoutError) as exc:
                last_exc = exc
                retry_delay = 2 ** attempt * 5
                logger.warning(
                    "Connection/timeout error on attempt %d/%d for Express Bot: %s. "
                    "Retrying in %ds.",
                    attempt, max_retries, exc, retry_delay,
                )
                await asyncio.sleep(retry_delay)

            except ClientResponseError as exc:
                last_exc = exc
                logger.error(
                    "HTTP error on attempt %d/%d for Express Bot: %s",
                    attempt, max_retries, exc,
                )
                break

        return {
            "status": "failed",
            "error": str(last_exc) if last_exc else "unknown error",
            "attempts": max_retries,
        }


    async def send_html(
        self,
        html_content: str,
        title: Optional[str] = None,
        priority: str = "normal",
    ) -> dict[str, Any]:
        """Send an HTML variant (Express Bot may support rich messages).

        Args:
            html_content: HTML-formatted message body.
            title: Optional heading.
            priority: Priority level.

        Returns:
            Delivery result dict.
        """
        payload = {
            "token": self._token,
            "channel": "ai-assistant",
            "priority": priority,
            "content": html_content,
            "format": "html",
        }
        if title:
            payload["title"] = title

        max_retries = 3
        last_exc: Optional[Exception] = None

        for attempt in range(1, max_retries + 1):
            try:
                async with aiohttp.ClientSession(timeout=self._timeout) as session:
                    async with session.post(
                        self._webhook_url,
                        json=payload,
                        headers={"Content-Type": "application/json"},
                    ) as resp:
                        if 200 <= resp.status < 300:
                            return {"status": "delivered", "http_status": resp.status}

                        logger.warning(
                            "Express Bot HTML delivery returned %d (attempt %d)",
                            resp.status, attempt,
                        )

            except (ClientConnectorError, ServerTimeoutError) as exc:
                last_exc = exc
                retry_delay = 2 ** attempt * 5
                await asyncio.sleep(retry_delay)

            except ClientResponseError as exc:
                logger.error(
                    "HTML delivery HTTP error on attempt %d/%d: %s",
                    attempt, max_retries, exc,
                )
                break

        return {
            "status": "failed",
            "error": str(last_exc) if last_exc else "unknown error",
            "attempts": max_retries,
        }


# ------------------------------------------------------------------
# Private helpers
# ------------------------------------------------------------------


