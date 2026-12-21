"""规则集。每条规则都要能指到具体元素，说得出差多少像素。"""

from __future__ import annotations

from dataclasses import dataclass

SEVERITY = {"error": 3, "warn": 1}
WEIGHT = {"error": 12, "warn": 5}


@dataclass
class Issue:
    rule: str
    severity: str
    target: str
    message: str
    delta: float | None = None

    def as_dict(self):
        d = {
            "rule": self.rule,
            "severity": self.severity,
            "target": self.target,
            "message": self.message,
        }
        if self.delta is not None:
            d["delta"] = round(self.delta, 2)
        return d


def _edge_issues(boxes, guides, axis):
    out = []
    rule = "G101" if axis == "col" else "G102"
    for b in boxes:
        if axis not in (b.get("data-snap") or "").split():
            continue
        edges = [b.x, b.cx, b.right] if axis == "col" else [b.y, b.bottom]
        dist, line = min(
            (guides.nearest(axis, e)[0], guides.nearest(axis, e)[1]) for e in edges
        )
        if dist is None:
            continue
        if dist > guides.tolerance:
            out.append(
                Issue(
                    rule,
                    "error",
                    b.label(),
                    f"{axis} 边缘离最近参考线 {dist:.1f}px（>{guides.tolerance}）",
                    dist,
                )
            )
    return out


def g101_off_column(boxes, guides):
    return _edge_issues(boxes, guides, "col")


def g102_off_row(boxes, guides):
    return _edge_issues(boxes, guides, "row")


def g103_baseline(boxes, guides):
    out = []
    for b in boxes:
        if b.get("data-role") not in ("text", "caption"):
            continue
        delta = abs(b.bottom - guides.baseline)
        if delta > guides.tolerance:
            out.append(
                Issue(
                    "G103", "error", b.label(), f"文字底边离基线 {delta:.1f}px", delta
                )
            )
    return out


def g104_rhythm(boxes, guides):
    """同一 data-flow 组内，相邻元素间距必须是 unit 的整数倍。"""
    out = []
    groups = {}
    for b in boxes:
        flow = b.get("data-flow")
        if flow:
            groups.setdefault(flow, []).append(b)
    for flow, members in groups.items():
        members.sort(key=lambda b: b.y)
        for prev, cur in zip(members, members[1:]):
            gap = cur.y - prev.bottom
            off = gap % guides.unit if guides.unit else 0
            miss = min(off, guides.unit - off)
            if miss > guides.tolerance:
                out.append(
                    Issue(
                        "G104",
                        "warn",
                        cur.label(),
                        f"flow={flow} 间距 {gap}px 不是 {guides.unit} 的倍数",
                        miss,
                    )
                )
    return out


def g105_gutter(boxes, guides):
    """边缘必须落在列上；允许 tolerance 的余量，整幅铺满的块除外。"""
    out = []
    if not guides.columns:
        return out
    lo, hi = guides.columns[0], guides.columns[-1]
    for b in boxes:
        if b.get("data-bleed"):
            continue
        if b.x < lo + guides.tolerance and b.right > hi - guides.tolerance:
            continue
        worst = 0.0
        for edge in (b.x, b.right):
            dist, _ = guides.nearest("col", edge)
            if dist is not None:
                worst = max(worst, dist)
        if worst > guides.tolerance:
            out.append(
                Issue(
                    "G105",
                    "warn",
                    b.label(),
                    f"边缘离最近列 {worst:.0f}px，没落在栅格上",
                    worst,
                )
            )
    return out


def g106_overlap(boxes, guides):
    out = []
    for i, a in enumerate(boxes):
        if a.get("data-role") == "container":
            continue
        for b in boxes[i + 1 :]:
            if b.get("data-role") == "container":
                continue
            if a.get("data-overlap") == "allow" or b.get("data-overlap") == "allow":
                continue
            ga, gb = a.get("data-group"), b.get("data-group")
            if ga and ga == gb:
                continue
            w = min(a.right, b.right) - max(a.x, b.x)
            h = min(a.bottom, b.bottom) - max(a.y, b.y)
            if w > guides.tolerance and h > guides.tolerance:
                out.append(
                    Issue(
                        "G106",
                        "error",
                        f"{a.label()}×{b.label()}",
                        f"重叠 {w}×{h}px 且未声明 data-overlap/data-group",
                        min(w, h),
                    )
                )
    return out


def g107_escape(boxes, guides):
    out = []
    for b in boxes:
        over = max(0, -b.x, -b.y, b.right - guides.width, b.bottom - guides.height)
        if over > guides.tolerance:
            out.append(Issue("G107", "error", b.label(), f"出画布 {over}px", over))
    return out


RULES = {
    "column": g101_off_column,
    "row": g102_off_row,
    "baseline": g103_baseline,
    "rhythm": g104_rhythm,
    "gutter": g105_gutter,
    "overlap": g106_overlap,
    "escape": g107_escape,
}
ALL = tuple(RULES)


def run(boxes, guides, enabled=ALL):
    issues = []
    for name in enabled:
        fn = RULES.get(name)
        if fn is None:
            raise KeyError(f"未知规则 {name}")
        issues.extend(fn(boxes, guides))
    order = {"error": 0, "warn": 1}
    issues.sort(key=lambda i: (order[i.severity], i.rule, i.target))
    return issues
