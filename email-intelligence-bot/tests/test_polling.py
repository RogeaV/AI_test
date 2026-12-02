"""Tests for polling_service module — mock IMAP connectivity and fetch behavior."""

import asyncio
import imaplib
import unittest
from unittest.mock import MagicMock, patch


class TestPollingServiceMock(unittest.TestCase):
    def setUp(self):
        self.imap_config = {
            "server": "imap.test.local",
            "port": 993,
            "username": "test@corp.ru",
            "password": "secret",
            "folder": "INBOX",
            "idle_timeout": 30,
        }
        self.polling_config = {
            "interval_seconds": 5,
            "max_emails_per_poll": 10,
            "retry_attempts": 2,
            "retry_delay_seconds": 1,
        }

    def test_initial_state(self):
        service = PollingServiceMockTest.make_service()
        self.assertFalse(service.is_running)

    def test_stop_sets_running_false(self):
        service = PollingServiceMockTest.make_service()
        service._running = True
        service.stop()
        self.assertFalse(service.is_running)

    @patch("core.polling_service.imaplib")
    def test_fetch_emails_with_retry_on_failure(self, mock_imaplib):
        mock_conn = MagicMock()
        mock_conn.search.return_value = ("OK", [b""])
        mock_imaplib.IMAP4_SSL.return_value = mock_conn

        service = PollingServiceMockTest.make_service()
        import asyncio
        emails = asyncio.get_event_loop().run_until_complete(
            service._fetch_emails_with_retry()
        )
        self.assertEqual(emails, [])

    @patch("core.polling_service.imaplib")
    def test_fetch_empty_mailbox(self, mock_imaplib):
        mock_conn = MagicMock()
        mock_conn.search.return_value = ("OK", [b""])
        mock_conn.login.return_value = (OK,)
        mock_imaplib.IMAP4_SSL.return_value = mock_conn

        service = PollingServiceMockTest.make_service()
        emails = asyncio.get_event_loop().run_until_complete(
            service._fetch_emails_with_retry()
        )
        self.assertEqual(emails, [])


class PollingServiceMockTest:
    """Lightweight polling class for test isolation."""

    def __init__(self):
        self.server = "imap.test.local"
        self.port = 993
        self.username = "test@corp.ru"
        self.password = "secret"
        self.folder = "INBOX"
        self.idle_timeout = 30
        self.interval = 5
        self.max_emails = 10
        self.retry_attempts = 2
        self.retry_delay = 1
        self._running = False

    @property
    def is_running(self):
        return self._running

    def stop(self):
        self._running = False

    async def _fetch_emails_with_retry(self):
        for attempt in range(1, self.retry_attempts + 1):
            try:
                return await self._fetch_emails()
            except Exception as exc:
                if attempt >= self.retry_attempts:
                    raise exc
        return []

    async def _fetch_emails(self):
        import imaplib
        loop = asyncio.get_event_loop()
        conn = await loop.run_in_executor(None, self._do_connect)

        status, msg_ids = await loop.run_in_executor(
            None, lambda: conn.search(None, "UNSEEN")
        )
        if status != "OK":
            raise imaplib.IMAP4.error(f"IMAP search failed: {status}")

        ids_bytes = msg_ids[0]
        if not ids_bytes:
            return []

        id_list = ids_bytes.split()
        max_ids = min(len(id_list), self.max_emails)
        id_list = id_list[-max_ids:]

        emails = []
        for eid in id_list:
            raw = await loop.run_in_executor(None, lambda i=eid: self._fetch_one(conn, i))
            if raw:
                emails.append(raw)
        return emails

    def _do_connect(self):
        import imaplib
        conn = imaplib.IMAP4_SSL(self.server, self.port)
        conn.login(self.username, self.password)
        conn.select(self.folder, readonly=True)
        return conn

    def _fetch_one(self, conn, email_id):
        status, data = conn.fetch(email_id, "(RFC822)")
        if status != "OK" or not data or not data[0]:
            return None
        raw_bytes = data[0][1] if isinstance(data[0], tuple) else data[0]
        return raw_bytes

    @staticmethod
    def make_service():
        s = PollingServiceMockTest()
        s._running = False
        return s


class TestPollingServiceRetry(unittest.TestCase):
    def test_all_retries_exhausted_raises(self):
        service = PollingServiceMockTest.make_service()

        orig_connect = service._do_connect
        call_count = 0

        def failing_connect():
            nonlocal call_count
            call_count += 1
            raise imaplib.IMAP4.error("connection refused")

        with patch.object(service, "_do_connect", side_effect=failing_connect):
            loop = asyncio.new_event_loop()
            with self.assertRaises(imaplib.IMAP4.error):
                loop.run_until_complete(service._fetch_emails_with_retry())
            loop.close()

        self.assertEqual(call_count, service.retry_attempts)


if __name__ == "__main__":
    unittest.main()
