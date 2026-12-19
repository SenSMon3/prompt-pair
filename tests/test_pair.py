from pathlib import Path
import unittest
import json
import tempfile

from pair import evaluate, load_cases, score


class PairTests(unittest.IsolatedAsyncioTestCase):
    def test_trim_only(self):
        rows = [
            {"want": "写作", "a": " 写作\n", "b": "写作。"},
            {"want": "绘图", "a": "写作", "b": "绘图"},
            {"want": "追问", "a": "", "b": ""},
        ]
        self.assertEqual(score(rows), dict(a=1, b=1, improved=1, regressed=1, n=3))

    def test_bad_input(self):
        data = {"title": "Test", "a": "A", "b": "B", "labels": ["x"]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.json"
            for cases in (
                [],
                [{"text": "a", "want": "y"}],
                [{"text": "a", "want": "x"}] * 2,
            ):
                path.write_text(json.dumps({**data, "cases": cases}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_cases(path)

    async def test_only_prompts_and_text_sent(self):
        seen = []

        async def fake(text, model, system):
            seen.append((text, model, system))
            return {"thinking": "private", "content": system}

        data = {
            "title": "test",
            "a": "x",
            "b": "y",
            "labels": ["x", "y"],
            "cases": [{"text": "question", "want": "x"}],
        }
        result = await evaluate(data, "local", fake)
        self.assertEqual(seen, [("question", "local", "x"), ("question", "local", "y")])
        self.assertNotIn("private", json.dumps(result))
        self.assertEqual(result["scores"]["regressed"], 1)
