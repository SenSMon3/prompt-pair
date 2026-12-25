import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import demo
from compare import compare, explain, read, records


def parse(s, cases=False):
    return records(io.StringIO(s), "test", cases=cases)


def pair(s):
    return parse(s, True)


class RoutingCases(unittest.TestCase):
    def test_demo_answers(self):
        cases = read(demo.ROOT / "examples/cases.jsonl", cases=True)
        data = [json.loads(s) for s in (demo.ROOT / "examples/cases.jsonl").read_text("utf8").splitlines()]
        runs = []
        for name, router in (("a", demo.first), ("b", demo.second)):
            log = read(demo.ROOT / f"examples/{name}.jsonl")
            self.assertEqual(log, {r["id"]: frozenset(r["picked"]) for r in demo.route(router, data)})
            runs.append(log)
        result = compare(cases, *runs)
        self.assertEqual(result["correct"], {"a": 5, "b": 11})
        self.assertEqual(result["false_triggers"], {"a": 4, "b": 0})
        self.assertEqual([r["id"] for r in result["rows"] if r["outcome"] == "lost"], ["extend"])

    def test_same_set_in_another_order(self):
        cases = pair('{"id":"r","accept":[["translate","read"],["both"]]}')
        a, b = parse('{"id":"r","picked":["read","translate"]}'), parse('{"id":"r","picked":["both"]}')
        self.assertEqual(compare(cases, a, b)["counts"]["kept"], 1)

    def test_cannot_ignore_an_extra_call(self):
        state = explain({"read", "write"}, [frozenset(["read"])])
        self.assertFalse(state["ok"])
        self.assertEqual(state["closest"], [{"missing": [], "extra": ["write"]}])

    def test_tied_options_are_all_kept(self):
        state = explain({"x"}, [frozenset(["a"]), frozenset(["b"])])
        self.assertEqual(len(state["closest"]), 2)
        self.assertEqual(state["closest"][1], {"extra": ["x"], "missing": ["b"]})

    def test_only_mandatory_abstention_is_in_the_denominator(self):
        cases = pair('{"id":"r","accept":[[],["summarize"]]}')
        a = parse('{"id":"r","picked":[]}')
        b = parse('{"id":"r","picked":["mail"]}')
        result = compare(cases, a, b)
        self.assertEqual(result["abstain_cases"], 0)
        self.assertEqual(result["counts"]["lost"], 1)

    def test_blank_prediction_is_distinct_from_a_missing_row(self):
        cases = pair('{"id":"r","accept":[[]]}')
        abstain = parse('{"id":"r","picked":[]}')
        self.assertEqual(compare(cases, abstain, abstain)["counts"]["kept"], 1)
        with self.assertRaisesRegex(ValueError, "missing"):
            compare(cases, abstain, {})

    def test_row_order_is_irrelevant(self):
        cases = pair('{"id":"y","accept":[[]]}\n{"id":"x","accept":[["x"]]}')
        a = parse('{"id":"x","picked":["x"]}\n{"id":"y","picked":[]}')
        b = dict(reversed(list(a.items())))
        self.assertEqual(compare(cases, a, b)["counts"]["kept"], 2)

    def test_duplicate_fields_and_duplicate_ids(self):
        for raw in ('{"id":"r","id":"x","picked":[]}', '{"id":"r","picked":[]}\n{"id":"r","picked":[]}'):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, "duplicate"):
                parse(raw)

    def test_invalid_picks(self):
        for raw in ("1", "null", '"draw"', '["x","x"]', '[" x"]', "[false]", "[NaN]"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse('{"id":"r","picked":' + raw + '}')

    def test_broken_labels(self):
        for raw in ('[]', '[[] ,[]]', '[["a","b"],["b","a"]]', '["a"]'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                pair('{"id":"r","accept":' + raw + '}')

    def test_unknown_id(self):
        cases = pair('{"id":"r","accept":[[]]}')
        predicted = parse('{"id":"r","picked":[]}')
        with self.assertRaisesRegex(ValueError, "unexpected"):
            compare(cases, predicted, {**predicted, "s": set()})

    def test_empty_cases(self):
        with self.assertRaisesRegex(ValueError, "no labeled"):
            compare({}, {}, {})

    def test_cli_and_privacy(self):
        script = demo.ROOT / ".agents/skills/check-skill-routing/scripts/compare.py"
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder) / name for name in ["gold", "run1", "run2"]]
            contents = [
                '{"id":"42","text":"never printed","accept":[[]]}',
                '{"id":"42","picked":[]}',
                '{"id":"42","picked":["search"],"notes":"private contents"}',
            ]
            for f, content in zip(paths, contents):
                f.write_text(content, "utf-8-sig")
            def call():
                return subprocess.run([sys.executable, script, *paths, "--json"], capture_output=True)

            result = call()
            self.assertEqual(result.returncode, 1)
            self.assertNotIn(b"never printed", result.stdout + result.stderr)
            self.assertNotIn(b"private contents", result.stdout + result.stderr)
            self.assertEqual(json.loads(result.stdout)["counts"]["lost"], 1)
            paths[2].write_text(contents[1], "utf8")
            self.assertEqual(call().returncode, 0)
            paths[2].write_text("", "utf8")
            self.assertEqual(call().returncode, 2)


if __name__ == "__main__":
    unittest.main()
