"""Compare two sets of skill choices, keyed by stable test case IDs."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path


def distinct_fields(items):
    obj = {}
    for key, value in items:
        if key in obj:
            raise ValueError("duplicate JSON field")
        obj[key] = value
    return obj


def reject_number(_):
    raise ValueError("non-finite number")


def token(value):
    if (
        not isinstance(value, str)
        or not value
        or not value.isprintable()
        or value.strip() != value
        or len(value) > 180
    ):
        raise ValueError("expected a nonempty ID or skill name")
    return value


def choices(raw):
    if not isinstance(raw, list):
        raise ValueError("a list of skill names is required")
    names = frozenset(token(v) for v in raw)
    if len(names) != len(raw):
        raise ValueError("repeated skill name")
    return names


def allowed(row):
    options = row.get("accept")
    if not isinstance(options, list) or not options:
        raise ValueError("accept needs at least one option, use [[]] to abstain")
    parsed = [choices(group) for group in options]
    if len(parsed) != len(set(parsed)):
        raise ValueError("repeated acceptable answer")
    return parsed


def records(lines, source, *, cases=False):
    result = {}
    for number, raw in enumerate(lines, 1):
        if not raw.strip():
            continue
        try:
            row = json.loads(raw, object_pairs_hook=distinct_fields, parse_constant=reject_number)
            if not isinstance(row, dict):
                raise ValueError("expected an object")
            key = token(row.get("id"))
            if key in result:
                raise ValueError("duplicate case ID")
            result[key] = allowed(row) if cases else choices(row.get("picked"))
        except (ValueError, RecursionError) as exc:
            raise ValueError(f"{source}, line {number}: {exc}") from None
    return result


def read(path, *, cases=False):
    with path.open("r", encoding="utf-8-sig") as stream:
        return records(stream, path.name, cases=cases)


def explain(picked, accepted):
    """Keep every equally close option. The actual pass criterion is exact match."""
    result = {"picked": sorted(picked), "ok": picked in accepted}
    if not result["ok"]:
        score = min(len(picked ^ option) for option in accepted)
        result["closest"] = [
            {"missing": sorted(option - picked), "extra": sorted(picked - option)}
            for option in accepted
            if len(picked ^ option) == score
        ]
    return result


def compare(cases, first, second):
    if not cases:
        raise ValueError("no labeled cases")
    for label, run in (("A", first), ("B", second)):
        missing, extra = cases.keys() - run.keys(), run.keys() - cases.keys()
        if missing or extra:
            raise ValueError(
                f"{label} IDs do not match: missing={sorted(missing)}, unexpected={sorted(extra)}"
            )
    transitions = {(True, True): "kept", (True, False): "lost",
                   (False, True): "gained", (False, False): "missed"}
    rows = []
    for key, accepted in cases.items():
        a = explain(first[key], accepted)
        b = explain(second[key], accepted)
        rows.append({
            "id": key,
            "outcome": transitions[a["ok"], b["ok"]],
            "required_abstention": accepted == [frozenset()],
            "a": a, "b": b,
        })
    counts = Counter(r["outcome"] for r in rows)
    abstain = [r for r in rows if r["required_abstention"]]
    return {
        "total": len(rows),
        "correct": {key: sum(r[key]["ok"] for r in rows) for key in ("a", "b")},
        "abstain_cases": len(abstain),
        "false_triggers": {key: sum(not r[key]["ok"] for r in abstain) for key in ("a", "b")},
        "counts": {name: counts[name] for name in ("kept", "lost", "gained", "missed")},
        "rows": rows,
    }


def summary(report):
    n, ok, errors = report["total"], report["correct"], report["false_triggers"]
    lines = [
        f"Exact matches   A {ok['a']}/{n}   B {ok['b']}/{n}",
        f"False triggers  A {errors['a']}   B {errors['b']}   (must abstain: {report['abstain_cases']})",
    ]
    for outcome in ("lost", "gained", "missed", "kept"):
        ids = [r["id"] for r in report["rows"] if r["outcome"] == outcome]
        lines.append(f"{outcome:6}  {len(ids):3}   {', '.join(ids) or '-'}")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("cases", "a", "b"):
        p.add_argument(arg, type=Path)
    p.add_argument("--json", action="store_true", help="Show decisions and closest accepted sets")
    args = p.parse_args(argv)
    try:
        data = compare(read(args.cases, cases=True), read(args.a), read(args.b))
    except (OSError, ValueError, RecursionError) as exc:
        p.error(str(exc))
    output = json.dumps(data, indent=2, ensure_ascii=False) if args.json else summary(data)
    sys.stdout.buffer.write((output + "\n").encode("utf-8", "backslashreplace"))
    return int(data["counts"]["lost"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
