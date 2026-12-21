"""从 HTML/SVG 里取盒子。不跑布局引擎，只认显式几何标注。

显式标注是刻意的：生成出来的图本来就知道自己的坐标，
让检查器去猜 CSS 盒模型只会把不确定性搬进判据里。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser

VOID = {"br", "hr", "img", "input", "meta", "link", "source", "area", "base", "col"}
SKIP_TEXT = {"script", "style", "title", "head"}


@dataclass
class Box:
    tag: str
    x: int
    y: int
    w: int
    h: int
    attrs: dict = field(default_factory=dict)

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def cx(self):
        return self.x + self.w / 2

    def get(self, key, default=None):
        return self.attrs.get(key, default)

    def label(self):
        return self.get("data-id") or self.get("id") or self.tag

    def area(self):
        return max(0, self.w) * max(0, self.h)


class ExtractError(ValueError):
    pass


class BoxParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.boxes = []
        self._skip = 0
        self._flows = []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TEXT:
            self._skip += 1
        if self._skip:
            return
        a = {k: (v if v is not None else "") for k, v in attrs}
        flow = a.get("data-flow") or (self._flows[-1] if self._flows else None)
        if tag not in VOID:
            self._flows.append(flow)
        box = _box_from(tag, a)
        if box is not None:
            if flow and "data-flow" not in a:
                box.attrs["data-flow"] = flow
            self.boxes.append(box)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if self._flows:
            self._flows.pop()

    def handle_endtag(self, tag):
        if tag in SKIP_TEXT and self._skip:
            self._skip -= 1
        if self._flows:
            self._flows.pop()


def _num(value, name):
    try:
        v = float(str(value).strip().rstrip("px"))
    except (TypeError, ValueError):
        raise ExtractError(f"{name} 不是数字: {value!r}") from None
    return int(round(v))


def _box_from(tag, attrs):
    """data-box="x,y,w,h" 优先；SVG rect 退而认 x/y/width/height。"""
    if "data-box" in attrs:
        parts = [p.strip() for p in attrs["data-box"].split(",")]
        if len(parts) != 4:
            raise ExtractError(f"data-box 要四段, 得到 {attrs['data-box']!r}")
        x, y, w, h = (_num(p, "data-box") for p in parts)
    elif tag in ("rect", "image", "foreignObject") and {
        "x",
        "y",
        "width",
        "height",
    } <= set(attrs):
        x = _num(attrs["x"], "x")
        y = _num(attrs["y"], "y")
        w = _num(attrs["width"], "width")
        h = _num(attrs["height"], "height")
    else:
        return None
    if w < 0 or h < 0:
        raise ExtractError(f"{tag} 宽高为负")
    return Box(tag, x, y, w, h, attrs)


def extract(html):
    parser = BoxParser()
    try:
        parser.feed(html)
        parser.close()
    except ExtractError:
        raise
    except Exception as exc:  # HTMLParser 对烂输入比较宽容，留个兜底
        raise ExtractError(f"HTML 解析失败: {exc}") from exc
    return parser.boxes
