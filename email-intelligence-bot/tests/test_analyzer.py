"""Tests for nlp_analyzer module — sentiment analysis and recommendation generation."""

import unittest
from core.nlp_analyzer import NLPAnalyzer


class TestNLPAnalyzerMock(unittest.TestCase):
    def setUp(self):
        self.analyzer = NLPAnalyzer({"api_key": "mock", "model": "claude-sonnet-4"})

    def test_sentiment_negative_for_urgent(self):
        email_data = {"priority": "urgent", "body": "", "mentions": [], "has_attachments": False}
        result = self.analyzer._analyze_mock(email_data)
        self.assertEqual(result["sentiment"], "negative")
        self.assertEqual(result["priority"], "urgent")

    def test_sentiment_positive_for_low(self):
        email_data = {
            "priority": "low",
            "body": "Thank you for the update, everything looks good!",
            "mentions": [],
            "has_attachments": False,
        }
        result = self.analyzer._analyze_mock(email_data)
        self.assertEqual(result["sentiment"], "positive")

    def test_neutral_sentiment_for_normal(self):
        email_data = {
            "priority": "normal",
            "body": "Just a regular status update for the team.",
            "mentions": [],
            "has_attachments": False,
        }
        result = self.analyzer._analyze_mock(email_data)
        self.assertEqual(result["sentiment"], "neutral")

    def test_recommendations_for_mentions(self):
        email_data = {
            "priority": "normal",
            "body": "",
            "mentions": ["alice@corp.ru", "bob@corp.ru"],
            "has_attachments": False,
        }
        result = self.analyzer._analyze_mock(email_data)
        self.assertEqual(len(result["recommendations"]), 1)
        self.assertIn("Notify 2 mentioned user(s)", result["recommendations"][0])

    def test_recommendation_flag_for_urgent(self):
        email_data = {
            "priority": "urgent",
            "body": "System is down right now!",
            "mentions": [],
            "has_attachments": False,
        }
        result = self.analyzer._analyze_mock(email_data)
        self.assertIn("Flag for immediate attention", result["recommendations"])

    def test_deadline_detection(self):
        email_data = {
            "priority": "normal",
            "body": "Please check the deadline by Friday.",
            "mentions": [],
            "has_attachments": False,
        }
        result = self.analyzer._analyze_mock(email_data)
        recommendations_str = " ".join(result["recommendations"])
        self.assertIn("deadline", recommendations_str.lower())

    def test_action_items_extraction(self):
        email_data = {
            "priority": "high",
            "body": "Please review the documents.\nНужно сделать отчёт до пятницы.",
            "mentions": [],
            "has_attachments": False,
        }
        result = self.analyzer._analyze_mock(email_data)
        self.assertGreaterEqual(len(result["action_items"]), 1)

    def test_focus_areas_sentiment(self):
        email_data = {
            "priority": "urgent",
            "body": "",
            "mentions": [],
            "has_attachments": False,
        }
        result = self.analyzer._analyze_mock(email_data)
        focus = result["focus_areas"]
        self.assertEqual(focus["sentiment"], "negative")
        self.assertGreaterEqual(focus["actions_required"], 0)

    def test_focus_areas_deadlines_false(self):
        email_data = {
            "priority": "normal",
            "body": "No deadlines in this message at all.",
            "mentions": [],
            "has_attachments": False,
        }
        result = self.analyzer._analyze_mock(email_data)
        self.assertFalse(result["focus_areas"]["deadlines"])


if __name__ == "__main__":
    unittest.main()
