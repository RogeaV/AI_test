"""Output Formatter module — format recommendations for delivery channels."""

import html
import json
import logging
from typing import Any, Optional


logger = logging.getLogger(__name__)


class OutputFormatter:
    """Formats NLP analysis results into chatbot or email-ready output.

    Supports Markdown and HTML renderers with channel-specific layout
    conventions.
    """

    def __init__(self, timezone_str: str = "Europe/Moscow") -> None:
        self.timezone_str = timezone_str

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def format_for_chatbot(
        self,
        analysis: dict[str, Any],
        email_from: str = "",
        email_to: str = "",
        subject: str = "",
        date: Optional[str] = None,
    ) -> str:
        """Format analysis into a chat-friendly Markdown string.

        Args:
            analysis: NLP analysis result dict.
            email_from: Sender address.
            email_to: Recipient address.
            subject: Email subject line.
            date: Optional ISO or human-readable date string.

        Returns:
            Markdown-formatted recommendation block.
        """
        ts = f"  🕐 {date}" if date else "  🕐 <timestamp>"
        lines = [
            f"**📧 Письмо от:** `{email_from}` → `{email_to}`",
            f"{ts}",
            f"**📌 Тема:** {subject}",
            "",
            f"**😊 Тональность:** {analysis.get('sentiment', 'neutral')}",
            f"**🔥 Приоритет:** {analysis.get('priority', 'medium')}",
        ]

        action_items = analysis.get("action_items", [])
        if action_items:
            lines.append("")
            lines.append("**⚡ Действия:**")
            for i, action in enumerate(action_items, 1):
                lines.append(f"   {i}. {action}")

        deadlines = analysis.get("deadlines", [])
        if deadlines:
            lines.append("")
            lines.append("**📅 Дедлайны:**")
            for dl in deadlines:
                dl_str = str(dl) if not isinstance(dl, str) else dl
                lines.append(f"   • {dl_str[:200]}")

        focus_areas = analysis.get("focus_areas", {})
        mentions = analysis.get("mentions", [])
        if mentions:
            lines.append("")
            lines.append("**👥 Упоминания:**")
            for m in mentions:
                lines.append(f"   • {m}")

        if isinstance(focus_areas, dict) and focus_areas.get("deadlines"):
            pass  # deadlines already shown above

        rec = analysis.get("recommended_response", "")
        if rec:
            lines.append("")
            lines.append("**💬 Рекомендация:**")
            lines.append(f"   {rec}")

        return "\n".join(lines)

    def format_for_email(
        self,
        analysis: dict[str, Any],
        email_from: str = "",
        email_to: str = "",
        subject: str = "",
        date: Optional[str] = None,
    ) -> str:
        """Format analysis into an HTML report for email delivery.

        Args:
            analysis: NLP analysis result dict.
            email_from: Sender address.
            email_to: Recipient address.
            subject: Email subject line.
            date: Optional ISO or human-readable date string.

        Returns:
            HTML-formatted recommendation block.
        """
        ts = f"<p>🕐 <i>{html.escape(str(date))}</i></p>" if date else ""

        action_items_html = self._render_section(
            "⚡ Действия", [str(a) for a in analysis.get("action_items", [])]
        )
        deadlines_items = [
            str(dl)[:200] for dl in analysis.get("deadlines", [])
        ]
        deadlines_html = self._render_section("📅 Дедлайны", deadlines_items)
        mentions = analysis.get("mentions", [])
        mentions_html = self._render_section(
            "👥 Упоминания", [str(m) for m in mentions]
        ) if mentions else ""

        rec = analysis.get("recommended_response", "")
        rec_html = f"<p><strong>💬 Рекомендация:</strong><br>{html.escape(rec)}</p>" if rec else ""

        html_body = f"""\
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<style>
  body {{ font-family: Arial, sans-serif; color: #333; line-height: 1.6; }}
  h2 {{ color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 6px; }}
  table {{ border-collapse: collapse; width: 100%; margin: 8px 0; }}
  th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
  th {{ background-color: #3498db; color: white; }}
  .meta {{ color: #666; font-size: 0.9em; }}
</style>
</head>
<body>
<h2>🤖 Email Intelligence — Анализ письма</h2>
<p class="meta"><strong>От:</strong> {html.escape(email_from)} | <strong>К:</strong> {html.escape(email_to)}</p>
<p class="meta"><strong>Тема:</strong> {html.escape(subject)}</p>
{ts}

<table>
<tr><th>Параметр</th><th>Значение</th></tr>
<tr><td>Тональность</td><td>{html.escape(str(analysis.get('sentiment', 'neutral')))}</td></tr>
<tr><td>Приоритет</td><td>{html.escape(str(analysis.get('priority', 'medium')))}</td></tr>
</table>

{action_items_html}
{deadlines_html}
{mentions_html}
{rec_html}
</body>
</html>"""
        return html_body

    def format_for_json(
        self,
        analysis: dict[str, Any],
        email_from: str = "",
        email_to: str = "",
        subject: str = "",
    ) -> str:
        """Format analysis into a JSON string for programmatic consumption.

        Args:
            analysis: NLP analysis result dict.
            email_from: Sender address.
            email_to: Recipient address.
            subject: Email subject line.

        Returns:
            Pretty-printed JSON string.
        """
        payload = {
            "metadata": {
                "from": email_from,
                "to": email_to,
                "subject": subject,
            },
            "analysis": analysis,
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _render_section(
        title: str, items: list[str]
    ) -> str:
        """Render a named section as an HTML table or message."""
        if not items:
            return ""

        rows = "".join(
            f"<tr><td>{html.escape(item)}</td></tr>" for item in items[:10]
        )
        return (
            f"<h3>✏️ {title}</h3>\n"
            f"<table>\n<tr><th>Пункт</th></tr>\n{rows}\n</table>\n"
        )
