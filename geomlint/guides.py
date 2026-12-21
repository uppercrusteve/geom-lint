"""参考线文件的读取、校验与推导。

参考线必须在看元素之前就固定下来，否则规则会跟着元素走，
「歪了」就永远判不出来。
"""

from __future__ import annotations

import json

DEFAULT_TOL = 2
MAX_SIDE = 20000


class GuideError(ValueError):
    """guides.json 结构不合法。"""


class Guides:
    __slots__ = (
        "width",
        "height",
        "columns",
        "rows",
        "baseline",
        "unit",
        "tolerance",
        "gutters",
    )

    def __init__(
        self,
        width,
        height,
        columns,
        rows,
        baseline,
        unit,
        tolerance=DEFAULT_TOL,
        gutters=(),
    ):
        self.width = width
        self.height = height
        self.columns = tuple(columns)
        self.rows = tuple(rows)
        self.baseline = baseline
        self.unit = unit
        self.tolerance = tolerance
        self.gutters = tuple(tuple(g) for g in gutters)

    @classmethod
    def from_dict(cls, raw):
        if not isinstance(raw, dict):
            raise GuideError("guides 必须是对象")
        canvas = raw.get("canvas")
        if not isinstance(canvas, dict):
            raise GuideError("缺 canvas")
        width = _pos_int(canvas.get("w"), "canvas.w")
        height = _pos_int(canvas.get("h"), "canvas.h")
        columns = _int_list(raw.get("columns", []), "columns")
        rows = _int_list(raw.get("rows", []), "rows")
        if not columns and not rows:
            raise GuideError("columns 和 rows 至少给一个")
        unit = _pos_int(raw.get("unit", 8), "unit")
        tolerance = _pos_int(raw.get("tolerance", DEFAULT_TOL), "tolerance")
        baseline = raw.get("baseline", height)
        if not isinstance(baseline, int) or not 0 <= baseline <= height:
            raise GuideError("baseline 越界")
        gutters = []
        for i, g in enumerate(raw.get("gutters", [])):
            if not isinstance(g, (list, tuple)) or len(g) != 2:
                raise GuideError(f"gutters[{i}] 必须是 [x0, x1]")
            x0, x1 = int(g[0]), int(g[1])
            if x0 > x1:
                raise GuideError(f"gutters[{i}] 顺序反了")
            gutters.append((x0, x1))
        for x in columns:
            if not 0 <= x <= width:
                raise GuideError(f"column {x} 超出画布")
        return cls(width, height, columns, rows, baseline, unit, tolerance, gutters)

    @classmethod
    def load(cls, path):
        try:
            with open(path, encoding="utf-8") as fh:
                raw = json.load(fh)
        except OSError as exc:
            raise GuideError(f"读不到 {path}: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise GuideError(f"guides JSON 坏了: {exc}") from exc
        return cls.from_dict(raw)

    @classmethod
    def derive(
        cls, width, height, cols=12, margin=40, gutter=24, unit=8, baseline=None
    ):
        """从栅格参数推参考线，省得手写。"""
        width = _pos_int(width, "width")
        height = _pos_int(height, "height")
        cols = _pos_int(cols, "cols")
        margin = _pos_int(margin, "margin")
        gutter = _pos_int(gutter, "gutter")
        usable = width - 2 * margin
        if usable <= cols * gutter:
            raise GuideError("边距或 gutter 太大，栅格放不下")
        pitch = usable / cols
        columns = [round(margin + i * pitch) for i in range(cols + 1)]
        gutters = [
            (round(columns[i + 1] - gutter / 2), round(columns[i + 1] + gutter / 2))
            for i in range(cols)
        ]
        rows = list(range(margin, height - margin + 1, unit))
        return cls(
            width,
            height,
            columns,
            rows,
            baseline if baseline is not None else height - margin,
            unit,
            DEFAULT_TOL,
            gutters,
        )

    def nearest(self, axis, value):
        """返回 (距离, 参考线)；没有参考线时距离为 None。"""
        pool = self.columns if axis == "col" else self.rows
        if not pool:
            return None, None
        best = min(pool, key=lambda g: abs(g - value))
        return abs(best - value), best

    def as_dict(self):
        return {
            "canvas": {"w": self.width, "h": self.height},
            "columns": list(self.columns),
            "rows": list(self.rows),
            "baseline": self.baseline,
            "unit": self.unit,
            "tolerance": self.tolerance,
            "gutters": [list(g) for g in self.gutters],
        }


def _pos_int(value, name):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise GuideError(f"{name} 必须是正整数")
    if value > MAX_SIDE:
        raise GuideError(f"{name} 太大")
    return value


def _int_list(value, name):
    if not isinstance(value, list):
        raise GuideError(f"{name} 必须是数组")
    out = []
    for i, v in enumerate(value):
        if not isinstance(v, int) or isinstance(v, bool):
            raise GuideError(f"{name}[{i}] 必须是整数")
        out.append(v)
    return sorted(out)
