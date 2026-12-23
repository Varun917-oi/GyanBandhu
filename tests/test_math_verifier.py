import unittest
from unittest.mock import patch

from core.ai_engine import OpenRouterClient
from core.math_verifier import verify_numeric_equalities
from core.response_engine import ResponseProfile


class MathVerifierTests(unittest.TestCase):
    def test_accepts_correct_numeric_equalities(self):
        self.assertEqual(verify_numeric_equalities("2 + 3 = 5\n(8 / 4) = 2"), [])

    def test_reports_incorrect_numeric_equalities(self):
        issues = verify_numeric_equalities("2 + 3 = 6")
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].line, 1)
        self.assertEqual(issues[0].equation, "2 + 3 = 6")

    def test_skips_symbolic_and_unsafe_expressions(self):
        text = "x + 1 = 2\n__import__('os').system('bad') = 0"
        self.assertEqual(verify_numeric_equalities(text), [])

    def test_math_reply_requests_one_correction_for_bad_arithmetic(self):
        client = OpenRouterClient("test-key")
        with patch.object(client, "_post", side_effect=("2 + 3 = 6", "2 + 3 = 5")) as post:
            answer = client.reply([], "Calculate 2 + 3", ResponseProfile(subject="Mathematics"))
        self.assertEqual(answer, "2 + 3 = 5")
        self.assertEqual(post.call_count, 2)


if __name__ == "__main__":
    unittest.main()
