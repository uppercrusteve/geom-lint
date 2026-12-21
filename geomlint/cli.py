"""命令行入口。"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .extract import ExtractError, extract
from .guides import GuideError, Guides
from .report import render_json, render_text, summarize
from .rules import ALL, run


def build_parser():
    p = argparse.ArgumentParser(prog="geom-lint", description="对生成式版面跑几何谓词")
    p.add_argument("html", nargs="?", help="要检查的 HTML/SVG 文件；- 表示 stdin")
    p.add_argument("-g", "--guides", help="guides.json 路径")
    p.add_argument("--cols", type=int, default=12, help="没给 guides 时按此列数推导")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=800)
    p.add_argument("--margin", type=int, default=40)
    p.add_argument("--gutter", type=int, default=24)
    p.add_argument("--unit", type=int, default=8, help="节奏基准像素")
    p.add_argument("--rules", default="", help="逗号分隔，默认全开")
    p.add_argument("--json", action="store_true")
    p.add_argument("--fail-on", choices=("never", "error", "warn"), default="error")
    p.add_argument(
        "--print-guides", action="store_true", help="打印推导出的 guides.json 后退出"
    )
    p.add_argument("--version", action="version", version=__version__)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.guides:
            guides = Guides.load(args.guides)
        else:
            guides = Guides.derive(
                args.width, args.height, args.cols, args.margin, args.gutter, args.unit
            )
    except GuideError as exc:
        print(f"guides: {exc}", file=sys.stderr)
        return 2

    if args.print_guides:
        import json

        print(json.dumps(guides.as_dict(), ensure_ascii=False, indent=2))
        return 0

    if not args.html:
        print("要么给 html，要么加 --print-guides", file=sys.stderr)
        return 2
    try:
        if args.html == "-":
            html = sys.stdin.read()
        else:
            with open(args.html, encoding="utf-8") as fh:
                html = fh.read()
    except OSError as exc:
        print(f"读不到输入: {exc}", file=sys.stderr)
        return 2

    enabled = tuple(r.strip() for r in args.rules.split(",") if r.strip()) or ALL
    try:
        boxes = extract(html)
        issues = run(boxes, guides, enabled)
    except (ExtractError, KeyError) as exc:
        print(f"输入: {exc}", file=sys.stderr)
        return 2

    stats = summarize(issues, len(boxes))
    print(render_json(issues, stats) if args.json else render_text(issues, stats))
    if args.fail_on == "never":
        return 0
    if args.fail_on == "warn" and (stats["errors"] or stats["warns"]):
        return 1
    return 1 if stats["errors"] else 0
