from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings

from . import ai


@override_settings(AI_PRACTICE_MODE=True, ANTHROPIC_API_KEY="")
class CheckAITests(SimpleTestCase):
    # SimpleTestCase forbids database access, even if the user has saved notes.
    def test_practice_evaluation_uses_only_unsaved_samples(self):
        output = StringIO()
        with patch("notes.ai.ask_note", wraps=ai.ask_note) as ask:
            call_command("check_ai", stdout=output)
        self.assertEqual(ask.call_count, 4)
        for call in ask.call_args_list:
            self.assertIsNone(call.args[0].pk)
        report = output.getvalue()
        self.assertIn("Practice", report)
        self.assertIn("4 of 4 passed", report)
        self.assertEqual(report.count("s]"), 4)

    @override_settings(AI_PRACTICE_MODE=False)
    @patch("notes.ai.ask_note")
    def test_wrong_answers_and_provider_errors_fail_the_command(self, ask):
        ask.side_effect = ["none", "4040", ai.AIError("Try again."), "Ten dollars."]
        output = StringIO()
        with self.assertRaisesRegex(CommandError, "1 of 4 passed"):
            call_command("check_ai", stdout=output)
        report = output.getvalue()
        self.assertIn("Live", report)
        self.assertIn("Try again.", report)
        self.assertEqual(report.count("FAIL"), 2)
