"""Tests for delivery layer: ChatbotDelivery and EmailDelivery."""

import asyncio
import os
import sys
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

# Ensure the project root is on sys.path so imports work from tests/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


# ============================================================
# ChatbotDelivery tests
# ============================================================


class TestChatbotDelivery(unittest.TestCase):
    def setUp(self):
        self._orig_environ = dict(os.environ)
        os.environ["EXPRESS_BOT_TOKEN"] = "test-token-123"
        os.environ["EXPRESS_BOT_WEBHOOK_URL"] = "https://express-bot.corp/webhook"

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._orig_environ)

    @patch("aiohttp.ClientSession")
    @patch("aiohttp.ClientTimeout")
    def test_send_success(self, mock_timeout, mock_session_cls):
        """Mock POST returns 200 → delivered."""
        from delivery.chatbot_delivery import ChatbotDelivery

        mock_session = AsyncMock()
        mock_resp = AsyncMock()
        mock_resp.status = 200
        mock_resp.json = AsyncMock(return_value={"message_id": "msg-42"})
        mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_resp.__aexit__ = AsyncMock(return_value=None)
        mock_session.post.return_value.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)
        mock_session_cls.return_value = mock_session

        cb = ChatbotDelivery()
        result = asyncio.get_event_loop().run_until_complete(
            cb.send("body content", title="Test")
        )

        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["message_id"], "msg-42")
        mock_session.post.assert_called_once()
        call_kwargs = mock_session.post.call_args
        payload = call_kwargs[1]["json"]
        self.assertEqual(payload["token"], "test-token-123")
        self.assertIn("title", payload)

    @patch("aiohttp.ClientSession")
    @patch("aiohttp.ClientTimeout")
    def test_send_retries_on_timeout(self, mock_timeout, mock_session_cls):
        """Connection error → retries 3 times then returns failed."""
        from delivery.chatbot_delivery import ChatbotDelivery

        mock_session = AsyncMock()
        mock_resp = AsyncMock()
        mock_resp.status = 500
        mock_resp.json = AsyncMock(return_value={"error": "server error"})
        mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_resp.__aexit__ = AsyncMock(return_value=None)

        # Simulate connector error on every call
        side_effect = [
            OSError("connection refused"),
            OSError("connection refused"),
            OSError("connection refused"),
        ]
        mock_session.post.side_effect = side_effect
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)
        mock_session_cls.return_value = mock_session

        cb = ChatbotDelivery()
        result = asyncio.get_event_loop().run_until_complete(cb.send("body"))

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["attempts"], 3)
        self.assertEqual(mock_session.post.call_count, 3)

    @patch("aiohttp.ClientSession")
    @patch("aiohttp.ClientTimeout")
    def test_send_http_error_stops_early(self, mock_timeout, mock_session_cls):
        """ClientResponseError → break immediately (single attempt)."""
        from aiohttp import ClientResponseError

        from delivery.chatbot_delivery import ChatbotDelivery

        mock_resp = AsyncMock()
        mock_resp.status = 401

        async def raise_exc(*a, **kw):
            raise ClientResponseError(
                request=MagicMock(), history=MagicMock(), status=401
            )

        mock_resp.json = AsyncMock(return_value={})
        mock_resp.__aenter__ = AsyncMock(side_effect=raise_exc)
        mock_resp.__aexit__ = AsyncMock(return_value=None)

        mock_session = AsyncMock()
        mock_session.post.return_value = mock_resp
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)
        mock_session_cls.return_value = mock_session

        cb = ChatbotDelivery()
        result = asyncio.get_event_loop().run_until_complete(cb.send("body"))

        self.assertEqual(result["status"], "failed")

    @patch("aiohttp.ClientSession")
    @patch("aiohttp.ClientTimeout")
    def test_send_html_success(self, mock_timeout, mock_session_cls):
        """send_html returns delivered on 200."""
        from delivery.chatbot_delivery import ChatbotDelivery

        mock_resp = AsyncMock()
        mock_resp.status = 200
        mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_resp.__aexit__ = AsyncMock(return_value=None)

        mock_session = AsyncMock()
        mock_session.post.return_value = mock_resp
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)
        mock_session_cls.return_value = mock_session

        cb = ChatbotDelivery()
        result = asyncio.get_event_loop().run_until_complete(
            cb.send_html("<h1>report</h1>", title="HTML")
        )

        self.assertEqual(result["status"], "delivered")
        call_kwargs = mock_session.post.call_args
        payload = call_kwargs[1]["json"]
        self.assertEqual(payload["format"], "html")

    def test_missing_token_raises(self):
        """No EXPRESS_BOT_TOKEN → EnvironmentError."""
        os.environ.pop("EXPRESS_BOT_TOKEN", None)
        with self.assertRaises(EnvironmentError) as ctx:
            from delivery.chatbot_delivery import ChatbotDelivery

            ChatbotDelivery(token=None, webhook_url="http://x")

        self.assertIn("EXPRESS_BOT_TOKEN", str(ctx.exception))


# ============================================================
# EmailDelivery tests
# ============================================================


class TestEmailDelivery(unittest.TestCase):
    def setUp(self):
        self._orig_environ = dict(os.environ)
        os.environ["SMTP_USERNAME"] = "bot@corp.ru"
        os.environ["SMTP_PASSWORD"] = "secret-pass"
        os.environ["SMTP_SERVER"] = "smtp.corporate-domain.ru"

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._orig_environ)

    @patch("aiosmtplib.SMTP")
    def test_send_success_ssl(self, mock_smtp_cls):
        """SMTP login + send → delivered."""
        from delivery.email_delivery import EmailDelivery

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_smtp_cls.return_value = mock_client

        ed = EmailDelivery(ssl_enabled=True)
        result = asyncio.get_event_loop().run_until_complete(
            ed.send("user@corp.ru", "Subject", "<p>body</p>", is_html=True)
        )

        self.assertEqual(result["status"], "delivered")
        self.assertIn("message_id", result)
        mock_client.login.assert_called_once_with("bot@corp.ru", "secret-pass")
        mock_client.send_message.assert_called_once()

    @patch("aiosmtplib.SMTP")
    def test_send_success_startsmtls(self, mock_smtp_cls):
        """STARTTLS connection → delivered."""
        from delivery.email_delivery import EmailDelivery

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_smtp_cls.return_value = mock_client

        ed = EmailDelivery(ssl_enabled=False, port=587)
        result = asyncio.get_event_loop().run_until_complete(
            ed.send("user@corp.ru", "Subject", "plain body")
        )

        self.assertEqual(result["status"], "delivered")

    @patch("aiosmtplib.SMTP")
    def test_send_retries_on_smtp_error(self, mock_smtp_cls):
        """SMTPException → retries 3 times then returns failed."""
        from delivery.email_delivery import EmailDelivery

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(
            side_effect=[
                OSError("SMTP error"),
                OSError("SMTP error"),
                OSError("SMTP error"),
            ]
        )
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_smtp_cls.return_value = mock_client

        ed = EmailDelivery()
        result = asyncio.get_event_loop().run_until_complete(
            ed.send("user@corp.ru", "Subject", "body")
        )

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["attempts"], 3)
        self.assertEqual(mock_client.__aenter__.call_count, 3)

    @patch("aiosmtplib.SMTP")
    def test_send_bulk(self, mock_smtp_cls):
        """Bulk send gathers all results."""
        from delivery.email_delivery import EmailDelivery

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_smtp_cls.return_value = mock_client

        ed = EmailDelivery()
        results = asyncio.get_event_loop().run_until_complete(
            ed.send_bulk(
                ["a@corp.ru", "b@corp.ru"],
                "Subject",
                "<p>body</p>",
                is_html=True,
            )
        )

        self.assertEqual(len(results), 2)
        for r in results:
            self.assertEqual(r["status"], "delivered")

    def test_missing_password_raises(self):
        """No SMTP_PASSWORD → EnvironmentError."""
        os.environ.pop("SMTP_PASSWORD", None)
        with self.assertRaises(EnvironmentError) as ctx:
            from delivery.email_delivery import EmailDelivery

            EmailDelivery(server="x", port=465, username="y")

        self.assertIn("SMTP_PASSWORD", str(ctx.exception))

    def test_ssl_port_inference(self):
        """SSL env var or explicit arg determines default port."""
        os.environ.pop("SMTP_SSL", None)
        from delivery.email_delivery import _infer_port

        # No SSL → 587
        self.assertEqual(_infer_port(None), 587)
        # Explicit True → 465
        self.assertEqual(_infer_port(True), 465)
        # Explicit False → 587
        self.assertEqual(_infer_port(False), 587)

    @patch("aiosmtplib.SMTP")
    def test_attachments_included(self, mock_smtp_cls):
        """Attachments are encoded and attached to the MIME message."""
        import base64

        from delivery.email_delivery import EmailDelivery

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_smtp_cls.return_value = mock_client

        ed = EmailDelivery()
        attachments = [
            {
                "filename": "report.pdf",
                "content": base64.b64encode(b"fake pdf bytes").decode(),
                "mime_type": "application/pdf",
            }
        ]
        result = asyncio.get_event_loop().run_until_complete(
            ed.send("user@corp.ru", "Report", "<p>attached</p>", attachments=attachments)
        )

        self.assertEqual(result["status"], "delivered")


# ============================================================
# core.security.resolve_required tests
# ============================================================


class TestResolveRequired(unittest.TestCase):
    def test_returns_value_when_set(self):
        os.environ["TEST_SEC_KEY"] = "test-value"
        from core.security import resolve_required

        result = resolve_required("TEST_SEC_KEY")
        self.assertEqual(result, "test-value")

    def test_raises_when_missing(self):
        key = "_internal_test_remove_me"
        os.environ.pop(key, None)
        from core.security import resolve_required

        with self.assertRaises(EnvironmentError) as ctx:
            resolve_required(key)

        self.assertIn(key, str(ctx.exception))

    def test_empty_string_treated_as_missing(self):
        os.environ["_empty_test"] = ""
        from core.security import resolve_required

        with self.assertRaises(EnvironmentError):
            resolve_required("_empty_test")


if __name__ == "__main__":
    unittest.main()
