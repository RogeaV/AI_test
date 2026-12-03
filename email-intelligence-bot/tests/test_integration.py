"""Integration tests for Email Intelligence Bot using real SMTP (aiosmtpd).

Tests the FULL pipeline: send → receive → parse → NLP analyze → format output.
Uses aiosmtpd.create_server() — not mocks — to test real SMTP protocol delivery.
"""

import asyncio
import smtplib
import email.message as email_msg
import email.utils
import pytest


# ---------------------------------------------------------------------------
# Import from project source (run with: python -m pytest tests/test_integration.py)
# ---------------------------------------------------------------------------
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.email_parser import parse_email
from core.nlp_analyzer import NLPAnalyzer
from core.output_formatter import OutputFormatter


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class SMTPMailCapture:
    """Handler that stores received messages for inspection."""

    def __init__(self):
        self.messages = []

    async def handle_RCPT(self, server, origin, rcpts, authdata):
        return ("250 OK", rcpts)

    async def handle_DATA(self, server, smtp, envelope, msg_bytes):
        self.messages.append((envelope.mail_from, envelope.rcpt_tos, msg_bytes))
        return ("250 Message accepted for delivery", None)


def make_raw_message(subject: str = "Test", sender: str = "sender@test.local",
                     recipients: list[str] | None = None, body_text: str = "") -> bytes:
    """Build a RFC-5322 compliant raw email and return it as bytes."""
    if recipients is None:
        recipients = ["recipient@test.local"]

    msg = email_msg.EmailMessage()
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg["Date"] = email.utils.formatdate(localtime=True)
    msg.set_content(body_text, subtype="plain", charset="utf-8")
    return bytes(msg)


class SMTPServer:
    """Context manager that wraps aiosmtpd.create_server for use in tests."""

    def __init__(self, port: int = 8025):
        self.port = port
        self.capture = SMTPMailCapture()
        self.server = None
        self.loop = None

    async def start(self):
        import aiosmtpd.smtp as smtp_mod
        loop = asyncio.get_event_loop()
        # aiosmtpd.create_server takes a handler coroutine factory (not class)
        self.server = await aiosmtpd.create_server(
            "localhost", self.port,
            handler=self.capture,
            loop=loop,
        )
        await asyncio.sleep(0.2)  # let server bind and start listening
        return self

    async def stop(self):
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            await asyncio.sleep(0.1)

    @property
    def messages(self):
        return self.capture.messages


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_send_receive_parse_pipeline():
    """Full pipeline: SMTP send → receive → parse → NLP analyze → format."""
    async def _run():
        server = await SMTPServer(port=8025).start()
        try:
            # Build and send a realistic email
            subject = "URGENT: Team Meeting Dec 3rd at 14:00"
            sender = "alice@company.com"
            recipient = "bob@company.com"
            body = (
                "Hi team,\n\n"
                "We have an urgent meeting in conference room A today at 14:00.\n"
                "Please bring your Q4 reports. @charlie you need to prepare the slide deck.\n"
                "See the shared document for notes.\n\n"
                "Actions required:\n"
                "- Alice: finalize budget\n"
                "- Bob: update roadmap\n"
                "\nDeadline: EOD today."
            )

            raw = make_raw_message(subject, sender, [recipient], body)

            # Send via real SMTP protocol
            smtp = smtplib.SMTP("localhost", server.port, timeout=10)
            smtp.sendmail(sender, [recipient], raw)
            smtp.quit()

            # Verify email was received
            assert len(server.messages) == 1, "SMTP server should have received exactly 1 message"

            mail_from, rcpt_tos, msg_bytes = server.messages[0]
            assert mail_from == sender, "Sender address mismatch"
            assert recipient in rcpt_tos, "Recipient not found in delivery list"

            # Parse the raw email
            parsed = parse_email(msg_bytes)
            assert parsed["from"] == sender
            assert parsed["to"] == recipient
            assert parsed["subject"] == subject
            assert parsed["date"] != ""
            assert parsed["body"] is not None and len(parsed["body"]) > 50

            # Verify priority detection (keywords: urgent, deadline)
            assert parsed["priority"] == "urgent", f"Expected 'urgent' but got '{parsed['priority']}'"

            # NLP analysis (mock mode — no API key configured)
            analyzer = NLPAnalyzer()
            analysis = await analyzer.analyze(parsed)
            assert "priority" in analysis
            assert analysis["priority"] == "urgent"
            assert "sentiment" in analysis
            assert "action_items" in analysis
            assert isinstance(analysis["action_items"], list)
            assert "focus_areas" in analysis
            assert "deadlines" in analysis

            # Format for chatbot (markdown)
            formatter = OutputFormatter()
            md_output = formatter.format_for_chatbot(
                analysis=analysis,
                email_from=parsed["from"],
                email_to=parsed["to"],
                subject=parsed["subject"],
                date=parsed["date"],
            )

            assert "📧 Письмо от:" in md_output
            assert f"`{sender}`" in md_output
            assert f"`{recipient}`" in md_output
            assert "Приоритет:" in md_output or "🔥 Приоритет" in md_output
            assert "⚡ Действия" in md_output

        finally:
            await server.stop()

    asyncio.run(_run())


def test_markdown_formatting():
    """OutputFormatter.format_for_chatbot() returns valid markdown."""
    async def _run():
        server = await SMTPServer(port=8026).start()
        try:
            subject = "Markdown Test"
            sender = "markdown@test.com"
            recipient = "reader@test.com"
            body = "Please review the quarterly report. @manager@company.com needs to approve."

            raw = make_raw_message(subject, sender, [recipient], body)
            smtp = smtplib.SMTP("localhost", server.port, timeout=10)
            smtp.sendmail(sender, [recipient], raw)
            smtp.quit()

            assert len(server.messages) == 1
            mail_from, rcpt_tos, msg_bytes = server.messages[0]
            parsed = parse_email(msg_bytes)

            analyzer = NLPAnalyzer()
            analysis = await analyzer.analyze(parsed)

            formatter = OutputFormatter()
            md_output = formatter.format_for_chatbot(
                analysis=analysis,
                email_from=parsed["from"],
                email_to=parsed["to"],
                subject=parsed["subject"],
                date=parsed["date"],
            )

            # Verify markdown structure — bold headers with ** markers
            assert "**📧 Письмо от:**" in md_output
            assert f"`{sender}`" in md_output
            assert f"`{recipient}`" in md_output
            assert "**📌 Тема:**" in md_output
            assert subject in md_output

            # Verify sentiment rendering
            assert "Тональность" in md_output or "😊 Тональность" in md_output
            sentiment = analysis.get("sentiment", "neutral")
            assert sentiment in md_output.lower()

            # Verify priority rendering
            assert "Приоритет:" in md_output or "🔥 Приоритет" in md_output
            priority = analysis.get("priority", "normal")
            assert priority in md_output.lower()

        finally:
            await server.stop()

    asyncio.run(_run())


def test_html_formatting():
    """OutputFormatter.format_for_email() returns valid HTML."""
    async def _run():
        server = await SMTPServer(port=8027).start()
        try:
            subject = "HTML Report Test"
            sender = "html@test.com"
            recipient = "reportee@test.com"
            body = "Monthly performance metrics show improvement. Good progress on all KPIs."

            raw = make_raw_message(subject, sender, [recipient], body)
            smtp = smtplib.SMTP("localhost", server.port, timeout=10)
            smtp.sendmail(sender, [recipient], raw)
            smtp.quit()

            assert len(server.messages) == 1
            mail_from, rcpt_tos, msg_bytes = server.messages[0]
            parsed = parse_email(msg_bytes)

            analyzer = NLPAnalyzer()
            analysis = await analyzer.analyze(parsed)

            formatter = OutputFormatter()
            html_output = formatter.format_for_email(
                analysis=analysis,
                email_from=parsed["from"],
                email_to=parsed["to"],
                subject=parsed["subject"],
                date=parsed["date"],
            )

            # Verify HTML structure
            assert "<!DOCTYPE html>" in html_output
            assert "<html" in html_output
            assert "</html>" in html_output
            assert '<meta charset="utf-8">' in html_output
            assert "Email Intelligence" in html_output or "Интеллект" in html_output

            # Verify metadata is present and escaped properly
            assert sender in html_output
            assert recipient in html_output
            assert subject in html_output

            # Verify analysis fields rendered in table format
            assert "Тональность" in html_output
            assert "Приоритет" in html_output
            sentiment = analysis.get("sentiment", "neutral")
            assert sentiment in html_output.lower()
            priority = analysis.get("priority", "normal")
            assert priority in html_output.lower()

        finally:
            await server.stop()

    asyncio.run(_run())


def test_priority_detection():
    """Priority detection: different keywords → correct priority levels."""
    async def _run():
        server = await SMTPServer(port=8028).start()
        try:
            test_cases = [
                {
                    "name": "urgent_keywords",
                    "subject": "URGENT: System down - CRITICAL failure!",
                    "body": "The production server is down immediately. This is a critical issue requiring urgent attention. ASAP response needed.",
                    "expected_priority": "urgent",
                },
                {
                    "name": "high_escalation",
                    "subject": "Issue with deployment pipeline",
                    "body": "We are experiencing escalation of problems in the build system. Multiple errors detected. Contact manager for guidance.",
                    "expected_priority": "high",
                },
                {
                    "name": "normal_no_keywords",
                    "subject": "Weekly update",
                    "body": "Just a regular weekly status update. No special actions needed. FWIW all tasks are on track.",
                    "expected_priority": "normal",
                },
            ]

            for case in test_cases:
                # Send email through real SMTP
                raw = make_raw_message(
                    case["subject"],
                    "priority@test.com",
                    ["detect@test.com"],
                    case["body"],
                )

                smtp = smtplib.SMTP("localhost", server.port, timeout=10)
                smtp.sendmail("priority@test.com", ["detect@test.com"], raw)
                smtp.quit()

                # Verify message was received
                assert len(server.messages) == 1, f"Failed to receive message for: {case['name']}"

                mail_from, rcpt_tos, msg_bytes = server.messages[0]

                # Parse and check priority
                parsed = parse_email(msg_bytes)
                detected_priority = parsed["priority"]

                assert detected_priority == case["expected_priority"], (
                    f"Test '{case['name']}': expected priority='{case['expected_priority']}', "
                    f"but got '{detected_priority}'. Subject: {case['subject']}, Body snippet: {case['body'][:80]}"
                )

                # NLP sentiment should also align with priority
                analyzer = NLPAnalyzer()
                analysis = await analyzer.analyze(parsed)
                assert analysis["priority"] == case["expected_priority"], (
                    f"NLP analysis priority mismatch for '{case['name']}'"
                )

                # Clean up messages between test cases
                server.messages.clear()

        finally:
            await server.stop()

    asyncio.run(_run())


def test_multipart_email_parsing():
    """Test that multipart emails (with HTML + text parts) are parsed correctly."""
    async def _run():
        from email.mime.multipart import MIMEMultipart
        from email.mime.text import MIMEText

        server = await SMTPServer(port=8029).start()
        try:
            msg = MIMEMultipart("alternative")
            msg["From"] = "multipart@test.com"
            msg["To"] = "reader@test.com"
            msg["Subject"] = "Multipart Test Message"
            msg["Date"] = email.utils.formatdate(localtime=True)

            text_part = MIMEText(
                "Hello! This is the plain text version of the message.\n"
                "Please check for urgent items in this email.\n\n"
                "Deadline: end of day tomorrow.",
                "plain", "utf-8"
            )
            html_part = MIMEText(
                "<html><body><p>Hello!</p><p>This is the <b>HTML</b> version.</p>"
                "<p>Please check for urgent items in this email.</p></body></html>",
                "html", "utf-8"
            )

            msg.attach(text_part)
            msg.attach(html_part)

            raw = bytes(msg)

            smtp = smtplib.SMTP("localhost", server.port, timeout=10)
            smtp.sendmail("multipart@test.com", ["reader@test.com"], raw)
            smtp.quit()

            assert len(server.messages) == 1
            _, rcpt_tos, msg_bytes = server.messages[0]
            parsed = parse_email(msg_bytes)

            # Should have extracted body content (from text or HTML part)
            assert parsed["body"] is not None
            assert len(parsed["body"]) > 30

            # Should detect "urgent" keyword → priority = urgent
            assert parsed["priority"] == "urgent", f"Expected 'urgent' for multipart email but got '{parsed['priority']}'"

            # Verify headers survived multipart
            assert parsed["from"] == "multipart@test.com"
            assert parsed["to"] == "reader@test.com"
            assert parsed["subject"] == "Multipart Test Message"

        finally:
            await server.stop()

    asyncio.run(_run())


def test_attachment_detection():
    """Test that emails with attachments are detected correctly."""
    async def _run():
        from email.mime.multipart import MIMEMultipart
        from email.mime.base import MIMEBase
        from email.mime.text import MIMEText
        from email import encoders as mail_encoders

        server = await SMTPServer(port=8030).start()
        try:
            msg = MIMEMultipart()
            msg["From"] = "attachments@test.com"
            msg["To"] = "receiver@test.com"
            msg["Subject"] = "Email with attachments"
            msg["Date"] = email.utils.formatdate(localtime=True)

            # Add plain text body
            body_part = MIMEText("Please review the attached quarterly report.", "plain", "utf-8")
            msg.attach(body_part)

            # Add a fake attachment
            attachment = MIMEBase("application", "octet-stream")
            attachment.set_payload(b"fake file content for testing")
            mail_encoders.encode_base64(attachment)
            attachment.add_header("Content-Disposition", "attachment", filename="quarterly_report.pdf")
            msg.attach(attachment)

            raw = bytes(msg)

            smtp = smtplib.SMTP("localhost", server.port, timeout=10)
            smtp.sendmail("attachments@test.com", ["receiver@test.com"], raw)
            smtp.quit()

            assert len(server.messages) == 1
            mail_from, rcpt_tos, msg_bytes = server.messages[0]
            parsed = parse_email(msg_bytes)

            # Should detect attachment
            assert parsed["has_attachments"] is True, "Should detect has_attachments = true"
            assert "quarterly_report.pdf" in parsed["attachments"], (
                f"Attachment filename not found. Got: {parsed['attachments']}"
            )

        finally:
            await server.stop()

    asyncio.run(_run())
