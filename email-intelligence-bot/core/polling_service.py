"""IMAP Polling Service — fetches unseen emails on schedule."""

import asyncio
import imaplib
import logging
from email.message import Message
from email.parser import BytesParser
from email.policy import DEFAULT
from typing import Any

logger = logging.getLogger(__name__)


class PollingService:
    """Periodically polls IMAP for unseen emails.

    Supports idle mode and fetch mode. In production, connects to real IMAP server.
    This class is designed to be mockable for tests.
    """

    def __init__(self, imap_config: dict[str, Any], polling_config: dict[str, Any]):
        self.server = imap_config.get("server", "imap.example.com")
        self.port = imap_config.get("port", 993)
        self.username = imap_config.get("username", "")
        self.password = imap_config.get("password", "")
        self.folder = imap_config.get("folder", "INBOX")
        self.idle_timeout = imap_config.get("idle_timeout", 30)

        self.interval = polling_config.get("interval_seconds", 300)
        self.max_emails = polling_config.get("max_emails_per_poll", 20)
        self.retry_attempts = polling_config.get("retry_attempts", 3)
        self.retry_delay = polling_config.get("retry_delay_seconds", 60)

        self._running = False
        self._imap: imaplib.IMAP4_SSL | None = None
        self.cache: Any = None

    @property
    def is_running(self) -> bool:
        return self._running

    async def start(self, callback):
        """Start polling loop. Calls callback(list_of_raw_emails) each cycle."""
        self._running = True
        logger.info("PollingService started on %s:%d", self.server, self.port)
        while self._running:
            try:
                await self._poll_and_dispatch(callback)
            except Exception:
                logger.exception("Poll cycle failed")
            await asyncio.sleep(self.interval)

    def stop(self):
        """Signal the polling loop to stop."""
        self._running = False
        if self._imap:
            try:
                self._imap.logout()
            except Exception:
                pass
            self._imap = None
        logger.info("PollingService stopped")

    async def _poll_and_dispatch(self, callback):
        """Connect, fetch unseen emails, dispatch to callback."""
        email_list = await self._fetch_emails_with_retry()
        if not email_list:
            return

        # Deduplicate via cache before dispatching
        if self.cache:
            valid_emails = []
            for raw in email_list:
                eid = self._extract_id(raw)
                is_dup = False
                if asyncio.iscoroutinefunction(self.cache.is_duplicate):
                    is_dup = await self.cache.is_duplicate(eid)
                else:
                    is_dup = self.cache.is_duplicate_sync(eid)
                if not is_dup:
                    valid_emails.append(raw)
            email_list = valid_emails

        if not email_list:
            logger.info("No new emails after deduplication")
            return

        try:
            await callback(email_list)
        except Exception:
            logger.exception("Error in post-poll callback")

        # Mark processed emails as read via IMAP STORE +FLAGS \SEEN
        if self.cache and email_list:
            await self._mark_as_read(email_list)

    async def _mark_as_read(self, email_list):
        """Mark emails as read using IMAP STORE command."""
        loop = asyncio.get_event_loop()
        seen_ids = []
        for raw in email_list:
            eid = self._extract_id(raw)
            if eid:
                seen_ids.append(eid)
                # Record in cache so future polls skip it
                hash_val = await self.cache.compute_email_hash(
                    "", self._extract_from(raw), ""
                )
                await self.cache.store_email(eid, hash_val)

        if not seen_ids or not self._imap:
            return

        email_ids_str = ",".join(seen_ids)
        try:
            await loop.run_in_executor(
                None,
                lambda: self._imap.store(email_ids_str, "+FLAGS", "\\SEEN"),
            )
            logger.info("Marked %d emails as read via IMAP STORE", len(seen_ids))
        except Exception:
            logger.exception("Failed to mark emails as read via IMAP")

    def _extract_id(self, raw_email):
        """Extract a stable ID string from raw email bytes.
        
        First priority: Message-ID header. Fallback: hash of body content.
        """
        if isinstance(raw_email, (bytes, bytearray)):
            try:
                msg = BytesParser(policy=DEFAULT).parsebytes(raw_email)
                message_id = msg.get("Message-ID")
                if message_id:
                    return message_id.strip()
            except Exception:
                pass
            # Fallback to body hash for emails without Message-ID header
            from email.policy import DEFAULT as EMAIL_DEFAULT
            try:
                msg = BytesParser(policy=EMAIL_DEFAULT).parsebytes(raw_email)
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        ct = part.get_content_type()
                        if ct == "text/plain":
                            payload = part.get_payload(decode=True)
                            if payload:
                                charset = part.get_content_charset("utf-8")
                                body += payload.decode(charset, errors="replace")
                else:
                    payload = msg.get_payload(decode=True)
                    if payload:
                        charset = msg.get_content_charset("utf-8")
                        body = payload.decode(charset, errors="replace")
                import hashlib
                return "fallback:" + hashlib.sha256(body.encode()).hexdigest()[:32]
            except Exception:
                pass
            return raw_email[:40].hex()
        return str(raw_email)[:40]

    def _extract_from(self, raw_email):
        """Best-effort extraction of From header for hash computation."""
        try:
            msg = BytesParser(policy=DEFAULT).parsebytes(raw_email)
            return msg.get("From", "")
        except Exception:
            return ""

    async def _fetch_emails_with_retry(self):
        """Fetch unseen emails with retry logic."""
        last_exc = None
        for attempt in range(1, self.retry_attempts + 1):
            try:
                return await self._fetch_emails()
            except Exception as exc:
                last_exc = exc
                logger.warning("Poll attempt %d/%d failed: %s", attempt, self.retry_attempts, exc)
                if attempt < self.retry_attempts:
                    await asyncio.sleep(self.retry_delay)
        logger.error("All poll attempts failed: %s", last_exc)
        return []

    async def _fetch_emails(self):
        """Connect to IMAP and fetch unseen emails."""
        loop = asyncio.get_event_loop()
        self._imap = await loop.run_in_executor(None, self._do_connect)

        status, msg_ids = await loop.run_in_executor(
            None, lambda: self._imap.search(None, "UNSEEN")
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
            raw = await loop.run_in_executor(None, lambda i=eid: self._fetch_one(i))
            if raw:
                emails.append(raw)
        return emails

    def _do_connect(self):
        conn = imaplib.IMAP4_SSL(self.server, self.port)
        conn.login(self.username, self.password)
        conn.select(self.folder, readonly=True)
        return conn

    def _fetch_one(self, email_id):
        status, data = self._imap.fetch(email_id, "(RFC822)")
        if status != "OK" or not data or not data[0]:
            return None
        raw_bytes = data[0][1] if isinstance(data[0], tuple) else data[0]
        return raw_bytes
