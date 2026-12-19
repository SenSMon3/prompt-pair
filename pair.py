"""Run two system prompts on the same labeled examples with local Ollama."""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import httpx

from backend.services.ollama_bridge import OPTIONS, generate_once, list_models


def load_cases(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("需要 JSON 对象")
    for k in ("title", "a", "b"):
        if not isinstance(data.get(k), str) or not data[k].strip():
            raise ValueError(f"请提供 {k}")
    labels = data.get("labels")
    if (
        not isinstance(labels, list)
        or not labels
        or not all(isinstance(s, str) and s.strip() == s and s for s in labels)
        or len(set(labels)) != len(labels)
    ):
        raise ValueError("labels 应包含互不重复的非空字符串")
    if not isinstance(data.get("cases"), list) or not data["cases"]:
        raise ValueError("需要至少一个测试样例")
    seen = set()
    for i, row in enumerate(data["cases"], 1):
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("text"), str)
            or not row["text"].strip()
            or row["text"].strip() in seen
            or row.get("want") not in labels
        ):
            raise ValueError(f"样例 {i} 为空、重复或标签未定义")
        seen.add(row["text"].strip())
    return data


def score(rows: list[dict]) -> dict:
    correct = {p: 0 for p in ("a", "b")}
    improved = regressed = 0
    for row in rows:
        a, b = (row[p].strip() == row["want"] for p in ("a", "b"))
        correct["a"] += a
        correct["b"] += b
        improved += b and not a
        regressed += a and not b
    return {**correct, "n": len(rows), "improved": improved, "regressed": regressed}


async def evaluate(data: dict, model: str, generate=generate_once) -> dict:
    rows = []
    for i, case in enumerate(data["cases"], 1):
        row = {"text": case["text"], "want": case["want"]}
        for label in ("a", "b"):
            reply = await generate(row["text"], model=model, system=data[label])
            row[label] = reply["content"]
        rows.append(row)
        print(f"[{i}/{len(data['cases'])}] OK", file=sys.stderr, flush=True)
    return {
        "title": data["title"],
        "model": model,
        "options": OPTIONS.copy(),
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "prompts": {p: data[p] for p in ("a", "b")},
        "labels": data["labels"],
        "scores": score(rows),
        "rows": rows,
    }
