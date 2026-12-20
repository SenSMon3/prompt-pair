import json
from pathlib import Path
import unittest

from report import render
from pair import score


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(
            (Path(__file__).parents[1] / "examples" / "qwen.json").read_text("utf8")
        )

    def test_sample(self):
        self.assertEqual(self.data["scores"], score(self.data["rows"]))
        html = render(self.data)
        self.assertEqual(html.count("<article "), 12)
        self.assertEqual(html.count('data-state="gain"'), 3)
        self.assertEqual(html.count('data-state="loss"'), 2)

    def test_escapes_prompts_and_outputs(self):
        dangerous = "</div><script>alert(9)</script>"
        self.data["rows"][0]["a"] = dangerous
        self.data["prompts"]["b"] = dangerous
        self.assertNotIn(dangerous, render(self.data))

    def test_checked_in_report_is_current(self):
        page = Path(__file__).parents[1] / "examples" / "qwen.html"
        self.assertEqual(page.read_text(encoding="utf8"), render(self.data))

    def test_outside_filter_does_not_count_a_valid_but_wrong_label(self):
        self.data["rows"] = [
            dict(text="one", want="写作", a="配音", b="  绘图 "),
            dict(text="two", want="写作", a="", b="给你写一篇"),
        ]
        page = render(self.data)
        self.assertEqual(page.count('data-outside="1"'), 1)
        self.assertEqual(page.count('class="unlisted"'), 2)
        self.assertEqual(page.count('data-state="miss"'), 2)

    def test_sample_unlisted_count(self):
        self.assertIn("A 有 0 条、B 有 2 条", render(self.data))
