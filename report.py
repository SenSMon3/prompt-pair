"""Make a single offline HTML file from a prompt-pair result."""

import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path
from string import Template


def render(data):
    rows = data["rows"]
    labels = data["labels"]
    if not rows or not labels:
        raise ValueError("结果为空")
    counts = Counter()
    invalid = Counter()
    items = []
    matrix = {k: Counter() for k in labels}
    for i, row in enumerate(rows, start=1):
        expected = row["want"]
        flags = tuple(row[p].strip() == expected for p in ("a", "b"))
        status, caption = {
            (False, True): ("gain", "改对"),
            (True, False): ("loss", "退步"),
            (True, True): ("both", "都对"),
            (False, False): ("miss", "都错"),
        }[flags]
        counts[status] += 1
        counter = matrix[expected]
        counter["n"] += 1
        parts = []
        outside = False
        for key, ok in zip(("a", "b"), flags):
            counter[key] += ok
            color = "yes" if ok else "no"
            raw = escape(row[key]) if row[key].strip() else "（空回复）"
            if row[key].strip() not in labels:
                invalid[key] += 1
                outside = True
                raw = '<small class="unlisted">没按标签回答</small>' + raw
            parts.append(
                f'<div class="answer {color}" data-label="{key.upper()}">{raw}</div>'
            )
        invalid["rows"] += int(outside)
        items.append(
            f'<article data-state="{status}" data-outside="{int(outside)}"><span class="num">{i:02}</span>'
            f'<div class="query">{escape(row["text"])}</div>'
            f'<div class="want" data-label="预期">{escape(expected)}</div>'
            + "".join(parts)
            + f'<span class="tag {status}">{caption}</span></article>'
        )
    summary = []
    for label, c in matrix.items():
        delta = c["b"] - c["a"]
        color = "gain" if delta > 0 else "loss" if delta < 0 else "both"
        summary.append(
            f"<div><strong>{escape(label)}</strong><span>{c['a']}/{c['n']} → "
            f'{c["b"]}/{c["n"]}</span><b class="{color}">{delta:+d}</b></div>'
        )
    template = Template(
        Path(__file__).with_name("report.html.in").read_text(encoding="utf-8")
    )
    return template.substitute(
        title=escape(data["title"]),
        model=escape(data["model"]),
        time=escape(data["created"][:10]),
        options=escape(json.dumps(data["options"])),
        prompt_a=escape(data["prompts"]["a"]),
        prompt_b=escape(data["prompts"]["b"]),
        rows="".join(items),
        summary="".join(summary),
        n=len(rows),
        unlisted=invalid["rows"],
        unlisted_a=invalid["a"],
        unlisted_b=invalid["b"],
        a=counts["both"] + counts["loss"],
        b=counts["both"] + counts["gain"],
        gain=counts["gain"],
        loss=counts["loss"],
        miss=counts["miss"],
        both=counts["both"],
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("json_file", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    out = args.out or args.json_file.with_suffix(".html")
    try:
        if out.resolve() == args.json_file.resolve():
            raise ValueError("结果路径不能覆盖输入")
        report = render(json.loads(args.json_file.read_text(encoding="utf-8-sig")))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8", newline="\n")
    except (ValueError, TypeError, KeyError, OSError, AttributeError) as exc:
        cli.exit(1, f"prompt-pair: {exc}\n")


if __name__ == "__main__":
    main()
