"""NLP Analyzer module — Claude API integration for email analysis."""

import asyncio
import logging
from typing import Any

logger = logging.getLogger(__name__)


class NLPAnalyzer:
    """Analyzes parsed email content using Claude API or mock mode.

    In production, sends email text to Claude API and parses JSON responses.
    For tests, provides mock implementation without external dependencies.
    """

    SENTIMENT_MAP = {
        "urgent": "negative",
        "high": "neutral",
        "normal": "neutral",
        "low": "positive",
    }

    def __init__(self, claude_config: dict[str, Any] | None = None):
        self.claude_cfg = claude_config or {}
        self.api_key = self.claude_cfg.get("api_key", "")
        self.model = self.claude_cfg.get("model", "claude-sonnet-4-20250514")
        self.max_tokens = self.claude_cfg.get("max_tokens", 4096)
        self.temperature = self.claude_cfg.get("temperature", 0.3)

    def _is_configured(self) -> bool:
        return bool(self.api_key) and not self.api_key.startswith("${")

    async def analyze(self, email_data: dict[str, Any]) -> dict[str, Any]:
        """Analyze parsed email data and return structured result.

        Falls back to mock analysis if Claude API is not configured.
        """
        if self._is_configured():
            return await self._analyze_with_claude(email_data)
        return self._analyze_mock(email_data)

    async def _analyze_with_claude(self, email_data: dict[str, Any]) -> dict[str, Any]:
        """Send email to Claude API for analysis."""
        body = email_data.get("body", "") or ""
        subject = email_data.get("subject", "") or ""
        prompt = (
            f"Analyze the following email and return JSON with these fields:\n"
            f"- sentiment: positive/negative/neutral\n"
            f"- priority: urgent/high/normal/low\n"
            f"- recommendations: array of action items\n"
            f"- action_items: array of tasks to do\n"
            f"\nSubject: {subject}\nBody: {body[:2000]}\n\nReturn ONLY JSON."
        )

        try:
            import anthropic
            client = anthropic.Anthropic(api_key=self.api_key)
            msg = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: client.messages.create(
                    model=self.model,
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                    messages=[{"role": "user", "content": prompt}],
                ),
            )
            content = msg.content[0].text if hasattr(msg.content[0], 'text') else str(msg.content)

            import json as _json
            result = _json.loads(content)
        except Exception:
            logger.warning("Claude API analysis failed, falling back to mock")
            return self._analyze_mock(email_data)

        result.setdefault("priority", email_data.get("priority", "normal"))
        # Normalize focus_areas: Claude may return deadlines as bool or list
        fa = result.get("focus_areas", {})
        if isinstance(fa.get("deadlines"), bool):
            fa["deadlines"] = [body.lower()] if fa["deadlines"] else []
        elif not isinstance(fa.get("deadlines"), list):
            fa["deadlines"] = []
        # Normalize actions → action_items for downstream consumers
        if "actions" in result and "action_items" not in result:
            result["action_items"] = result["actions"]
        return result

    @staticmethod
    def _analyze_mock(email_data: dict[str, Any]) -> dict[str, Any]:
        """Return analysis without calling Claude API — for testing."""
        priority = email_data.get("priority", "normal")
        body = email_data.get("body", "") or ""
        mentions = email_data.get("mentions", [])

        sentiment = NLPAnalyzer.SENTIMENT_MAP.get(priority, "neutral")
        if any(kw in body.lower() for kw in ["спасибо", "thank", "good"]):
            if priority == "normal":
                sentiment = "positive"

        recommendations = []
        if mentions:
            recommendations.append(
                f"Notify {len(mentions)} mentioned user(s): {', '.join(mentions)}"
            )
        if priority in ("urgent", "high"):
            recommendations.append("Flag for immediate attention")
        if any(kw in body.lower() for kw in ["дедлайн", "deadline", "до"]):
            recommendations.append("Extract and track deadlines")
        if not email_data.get("has_attachments") and email_data.get("body"):
            expected = [kw for kw in ["файл", "attach", "document", "доклад"] if kw in body.lower()]
            if expected:
                recommendations.append(f"Expected but missing attachment: {expected[0]}")

        action_items = []
        action_keywords = ["сделай", "please", "need", "нужно", "задача"]
        for line in (body or "").split("\n"):
            line = line.strip()
            if any(kw in line.lower() for kw in action_keywords) and len(line) > 10:
                action_items.append(line[:200])

        # Normalize deadlines from bool to list of strings
        has_deadlines = any(kw in body.lower() for kw in ["deadline", "дедлайн"])
        deadlines_list = [body] if has_deadlines else []

        return {
            "sentiment": sentiment,
            "priority": priority,
            "mentions": mentions,
            "action_items": action_items,
            "deadlines": deadlines_list,
            "recommendations": recommendations,
            "focus_areas": {
                "actions_required": len(action_items),
                "deadlines": has_deadlines,
                "suggestions": len(recommendations),
                "sentiment": sentiment,
            },
        }
