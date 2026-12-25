"""Exercise two small, deliberately different keyword routers on the same inputs."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / ".agents/skills/check-skill-routing/scripts"))
from compare import compare, read, summary  # noqa: E402


def first(text):
    rules = [
        ("retouch", ("这张图", "色温")),
        ("translate", ("翻译",)),
        ("transcribe", ("字幕",)),
        ("draw", ("封面", "画一张")),
    ]
    return [name for name, keys in rules if any(word in text for word in keys)][:1]


def second(text):
    if any(word in text for word in ("先别", "怎么写", "是什么意思")):
        return []
    if "双语字幕" in text:
        return ["bilingual"]
    # This rule drops "扩成横版", even though the earlier router found it.
    rules = [
        ("retouch", ("色温",)),
        ("translate", ("翻译",)),
        ("transcribe", ("提取字幕",)),
        ("draw", ("画一张", "封面")),
    ]
    return [name for name, keys in rules if any(word in text for word in keys)]


def route(router, items):
    return [{"id": item["id"], "picked": router(item["text"])} for item in items]


def main():
    source = ROOT / "examples/cases.jsonl"
    labels = read(source, cases=True)
    items = [json.loads(line) for line in source.read_text("utf-8").splitlines() if line.strip()]
    logs = [route(fn, items) for fn in (first, second)]
    picks = [{row["id"]: frozenset(row["picked"]) for row in log} for log in logs]
    result = compare(labels, *picks)
    print(summary(result))
    return result


if __name__ == "__main__":
    main()
