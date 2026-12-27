"""Lesson 18. Check answers against the bundled notes without querying user data."""

import json
import re
from time import perf_counter

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from notes import ai
from notes.models import Note


# Sample note ID, question, expected keyword or missing-information response.
CASES = [
    (1, "What does get() return for a missing key?", "None"),
    (2, "What happens if no URL matches?", "404"),
    (3, "Who will design the home page?", "Sara"),
    (3, "How much does the website cost?", ai.MISSING),
]


class Command(BaseCommand):
    help = "Check AI answers on sample notes. Live mode makes billable API calls."

    def handle(self, *args, **options):
        fixture = settings.BASE_DIR / "notes" / "fixtures" / "sample_notes.json"
        rows = json.loads(fixture.read_text(encoding="utf-8"))
        samples = {row["pk"]: Note(**row["fields"]) for row in rows}
        mode = "Practice" if settings.AI_PRACTICE_MODE else "Live"
        self.stdout.write(f"{mode} mode, sample notes only")
        passed = 0
        for sample_id, question, expected in CASES:
            start = perf_counter()
            try:
                answer = ai.ask_note(samples[sample_id], question)
            except ai.AIError as error:
                result = f"ERROR ({error})"
            else:
                if re.search(rf"(?<!\w){re.escape(expected)}(?!\w)", answer, re.IGNORECASE):
                    result = "PASS"
                    passed += 1
                else:
                    result = f"FAIL (expected {expected})"
            self.stdout.write(f"{result} [{perf_counter() - start:.3f}s] {question}")

        score = f"{passed} of {len(CASES)} passed"
        if passed != len(CASES):
            raise CommandError(score)
        self.stdout.write(score)
