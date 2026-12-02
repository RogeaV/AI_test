"""Tests for email_parser module — @mentions, escalation keywords, prioritization."""

import unittest
from core.email_parser import parse_email, _extract_mentions, _determine_priority


class TestExtractMentions(unittest.TestCase):
    def test_single_mention(self):
        text = "Please check @user@example.com and confirm"
        result = _extract_mentions(text)
        self.assertIn("user@example.com", result)

    def test_multiple_mentions(self):
        text = "Contact @alice@corp.ru or @bob@corp.ru for info"
        result = _extract_mentions(text)
        self.assertIn("alice@corp.ru", result)
        self.assertIn("bob@corp.ru", result)

    def test_duplicate_mentions_returned_once(self):
        text = "Notify @user@corp.ru and @user@corp.ru about this"
        result = _extract_mentions(text)
        self.assertEqual(result.count("user@corp.ru"), 1)

    def test_no_mentions(self):
        text = "This email has no mentions at all"
        result = _extract_mentions(text)
        self.assertEqual(result, [])

    def test_empty_text(self):
        result = _extract_mentions("")
        self.assertEqual(result, [])


class TestDeterminePriority(unittest.TestCase):
    def test_urgent_with_escalation_keywords(self):
        body = "This is a critical problem that needs escalation now"
        result = _determine_priority(body, "", [])
        self.assertEqual(result, "high")

    def test_urgent_with_subject_keyword(self):
        body = "Regular content here"
        result = _determine_priority(body, "URGENT: Please review", [])
        self.assertEqual(result, "urgent")

    def test_high_with_russian_priority_keyword(self):
        body = "Regular email text"
        result = _determine_priority(body, "Важно: дедлайн завтра", [])
        self.assertEqual(result, "high")

    def test_normal_for_regular_email(self):
        body = "Just a regular status update for the team"
        result = _determine_priority(body, "Re: Weekly standup notes", [])
        self.assertEqual(result, "normal")

    def test_mentions_override_to_urgent(self):
        body = "Regular content without priority keywords"
        mentions = ["alice@corp.ru"]
        result = _determine_priority(body, "Meeting notes", mentions)
        self.assertEqual(result, "urgent")

    def test_low_keywords_present(self):
        body = "Just FYI — nothing urgent here"
        result = _determine_priority(body, "FWIW update", [])
        self.assertEqual(result, "normal")


class TestParseEmail(unittest.TestCase):
    def _make_mime_message(self):
        raw = b"""\
From: sender@corp.ru
To: recipient@corp.ru
Subject: Urgent: System outage report
Date: Mon, 01 Jan 2026 10:00:00 +0300
MIME-Version: 1.0
Content-Type: text/plain; charset=utf-8

Hello team, we have an urgent issue with the production server.\n\nPlease check @sysadmin@corp.ru for details.\n\nThanks,\nAdmin\
"""
        return raw

    def test_parse_basic_email(self):
        raw = self._make_mime_message()
        result = parse_email(raw)
        self.assertEqual(result["from"], "sender@corp.ru")
        self.assertEqual(result["to"], "recipient@corp.ru")
        self.assertIn("Urgent", result["subject"])
        self.assertIn("urgent", result["priority"])

    def test_parse_detects_mentions(self):
        raw = self._make_mime_message()
        result = parse_email(raw)
        self.assertIn("sysadmin@corp.ru", result["mentions"])
        self.assertTrue(result["has_attachments"] is False)

    def test_parse_empty_content(self):
        raw = b"From: empty@test.com\r\nSubject: Empty\r\n\r\n"
        result = parse_email(raw)
        self.assertEqual(result["priority"], "normal")
        self.assertEqual(result["mentions"], [])


if __name__ == "__main__":
    unittest.main()
