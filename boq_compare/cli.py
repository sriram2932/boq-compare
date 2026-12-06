"""Command line interface for boq-compare."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from boq_compare.compare import DEFAULT_THRESHOLD, compare
from boq_compare.model import load_boq
from boq_compare.report import render_json, render_markdown, render_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="boq-compare",
        description="Compare priced BOQs across bidders, line by line.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    cmp_parser = sub.add_parser(
        "compare",
        help="Compare two or more priced BOQ CSVs, one file per bidder.",
    )
    cmp_parser.add_argument("files", nargs="+", help="Priced BOQ CSV files")
    cmp_parser.add_argument(
        "--names",
        nargs="+",
        default=None,
        help="Bidder names, in the same order as the files",
    )
    cmp_parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        help="Outlier threshold as a share of the median rate "
        "(default 0.25, so 25%%)",
    )
    cmp_parser.add_argument(
        "--markdown", default=None, help="Write a Markdown report to this file"
    )
    cmp_parser.add_argument(
        "--json", default=None, help="Write the full comparison as JSON to this file"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command != "compare":
        return 2
    if args.names and len(args.names) != len(args.files):
        print(
            "error: --names must give one name per file",
            file=sys.stderr,
        )
        return 2
    try:
        boqs = [
            load_boq(path, bidder=name)
            for path, name in zip(
                args.files, args.names or [None] * len(args.files)
            )
        ]
        result = compare(boqs, threshold=args.threshold)
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    for boq in boqs:
        for warning in boq.warnings:
            print(f"warning [{boq.name}]: {warning}", file=sys.stderr)

    print(render_text(result), end="")
    if args.markdown:
        Path(args.markdown).write_text(render_markdown(result), encoding="utf-8")
        print(f"\nMarkdown report written to {args.markdown}")
    if args.json:
        Path(args.json).write_text(render_json(result), encoding="utf-8")
        print(f"JSON written to {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
