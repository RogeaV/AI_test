"""Engine module — glue that connects polling → parsing → analysis → formatting → delivery."""

import hashlib
import logging
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class EmailProcessor:
    """Wires all modules together into a single processing pipeline.

    Pipeline:
        raw emails (polling_service)
            → email_parser.parse_email  (mentions, priority, body)
            → NLPAnalyzer.analyze       (sentiment, action_items, focus_areas, deadlines)
            → OutputFormatter           (chatbot/markdown, email/html, json)
            → delivery callback         (chatbot or email)
            → EmailCache.store_email    (mark as processed for dedup)
    """

    def __init__(
        self,
        cache,
        parser_fn=None,
        nlp_analyzer=None,
        output_formatter=None,
        delivery_callback: Optional[Callable] = None,
    ):
        self.cache = cache
        self._parser = parser_fn or self._default_parse
        self._analyzer = nlp_analyzer
        self._formatter = output_formatter
        self._delivery = delivery_callback

    async def process_raw_emails(self, raw_emails: list) -> list[dict[str, Any]]:
        """Process a batch of raw email bytes through the full pipeline.

        Returns the list of formatted output dicts (one per non-duplicate email).
        Duplicates are skipped and logged.
        """
        results = []
        for raw in raw_emails:
            try:
                result = await self._process_single(raw)
                if result is not None:
                    results.append(result)
            except Exception:
                logger.exception("Failed to process a raw email")
        return results

    async def _process_single(self, raw_email) -> Optional[dict[str, Any]]:
        """Parse → analyze → format → deliver one email. Returns formatted output or None (duplicate)."""
        # 1. Parse
        parsed = self._parser(raw_email)
        if not parsed:
            logger.warning("Parser returned empty result, skipping")
            return None

        email_id = self._generate_email_id(parsed)

        # 2. Dedup via cache (C-4)
        is_dup = False
        if self.cache:
            if hasattr(self.cache, "is_duplicate"):
                is_dup = await self.cache.is_duplicate(email_id)
            elif hasattr(self.cache, "is_duplicate_sync"):
                is_dup = self.cache.is_duplicate_sync(email_id)
        if is_dup:
            logger.info("Skipping email (already processed): id=%s from=%s subject=%s",
                        email_id, parsed.get("from", ""), parsed.get("subject", ""))
            return None

        # 3. NLP Analysis (C-2)
        if self._analyzer:
            try:
                if hasattr(self._analyzer, "analyze"):
                    analysis = await self._analyzer.analyze(parsed)
                else:
                    analysis = self._analyzer.analyze(parsed)
            except Exception:
                logger.exception("NLP analysis failed for email id=%s", email_id)
                analysis = {}
        else:
            analysis = {}

        # 4. Format output (C-2)
        if self._formatter:
            formatted_md = self._formatter.format_for_chatbot(
                analysis=analysis,
                email_from=parsed.get("from", ""),
                email_to=parsed.get("to", ""),
                subject=parsed.get("subject", ""),
                date=parsed.get("date"),
            )
            formatted_html = self._formatter.format_for_email(
                analysis=analysis,
                email_from=parsed.get("from", ""),
                email_to=parsed.get("to", ""),
                subject=parsed.get("subject", ""),
                date=parsed.get("date"),
            )
            formatted_json = self._formatter.format_for_json(
                analysis=analysis,
                email_from=parsed.get("from", ""),
                email_to=parsed.get("to", ""),
                subject=parsed.get("subject", ""),
            )
        else:
            formatted_md = ""
            formatted_html = ""
            formatted_json = ""

        # 5. Deliver to callback (C-2)
        if self._delivery:
            try:
                delivery_payload = {
                    "markdown": formatted_md,
                    "html": formatted_html,
                    "json": formatted_json,
                    "analysis": analysis,
                    "parsed": parsed,
                }
                if hasattr(self._delivery, "__call__"):
                    await self._delivery(delivery_payload)
            except Exception:
                logger.exception("Delivery failed for email id=%s", email_id)

        # 6. Mark as processed in cache (C-4)
        if self.cache:
            try:
                if hasattr(self.cache, "store_email"):
                    await self.cache.store_email(email_id, email_id)
                elif hasattr(self.cache, "store_email_sync"):
                    self.cache.store_email_sync(email_id, email_id)
            except Exception:
                logger.warning("Failed to store email '%s' in cache", email_id)

        return {
            "email_id": email_id,
            "parsed": parsed,
            "analysis": analysis,
            "formatted_md": formatted_md,
            "formatted_html": formatted_html,
            "formatted_json": formatted_json,
        }

    @staticmethod
    def _generate_email_id(parsed: dict[str, Any]) -> str:
        """Generate a stable email ID for deduplication."""
        subject = parsed.get("subject", "") or ""
        from_addr = parsed.get("from", "") or ""
        date = parsed.get("date", "") or ""
        raw = f"{subject}|{from_addr}|{date}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]

    @staticmethod
    def _default_parse(raw_bytes) -> dict[str, Any]:
        """Default parser fallback."""
        try:
            from core.email_parser import parse_email as _parse
            return _parse(raw_bytes)
        except Exception:
            logger.exception("Default parser failed")
            return {}
