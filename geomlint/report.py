"""打分与输出。分数用于趋势，门限用于拦截，两者别混。"""

from __future__ import annotations

import json

from .rules import WEIGHT

GRADES = ((90, "A"), (75, "B"), (60, "C"), (40, "D"), (0, "F"))


def score(issues):
    lost = sum(WEIGHT.get(i.severity, 1) for i in issues)
    return max(0, 100 - lost)


def grade(value):
    for floor, letter in GRADES:
        if value >= floor:
            return letter
    return "F"


def summarize(issues, checked):
    value = score(issues)
    return {
        "checked": checked,
        "errors": sum(1 for i in issues if i.severity == "error"),
        "warns": sum(1 for i in issues if i.severity == "warn"),
        "score": value,
        "grade": grade(value),
    }


def render_text(issues, stats):
    lines = []
    for i in issues:
        lines.append(f"{i.severity.upper():5s} {i.rule} {i.target}: {i.message}")
    lines.append(
        f"-- {stats['checked']} 个盒子, 错误 {stats['errors']}, 警告 {stats['warns']}, "
        f"得分 {stats['score']} ({stats['grade']})"
    )
    return "\n".join(lines)


def render_json(issues, stats):
    return json.dumps(
        {"stats": stats, "issues": [i.as_dict() for i in issues]},
        ensure_ascii=False,
        indent=2,
    )
