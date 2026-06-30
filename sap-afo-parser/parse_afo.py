#!/usr/bin/env python3
"""SAP Analysis for Office workbook parser — CLI entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from afo_parser import __version__, parse_workbook
from afo_parser.models import WorkbookData
from afo_parser.report_builder import build_report


def scan_folder(folder: Path, recursive: bool = False) -> list[Path]:
    pattern = "**/*.xlsx" if recursive else "*.xlsx"
    return sorted(folder.glob(pattern))


def process_single(xlsx_path: Path, verbose: bool) -> WorkbookData:
    wb = parse_workbook(xlsx_path)
    if verbose:
        if wb.parse_errors and not wb.data_sources:
            print(f"[SKIP] {xlsx_path.name}: {wb.parse_errors[0]}", file=sys.stderr)
        elif wb.parse_errors:
            print(
                f"[WARN] {xlsx_path.name}: {len(wb.data_sources)} data source(s), "
                f"{wb.total_queries} query(ies) — {len(wb.parse_errors)} warning(s)",
                file=sys.stderr,
            )
        else:
            print(
                f"[OK]   {xlsx_path.name}: {len(wb.data_sources)} data source(s), "
                f"{wb.total_queries} query(ies), {wb.total_variables} variable(s)",
                file=sys.stderr,
            )
    return wb


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="parse_afo.py",
        description="Scan a folder of SAP Analysis for Office workbooks and produce a Markdown report.",
    )
    parser.add_argument("folder", type=Path, help="Folder containing .xlsx workbooks")
    parser.add_argument(
        "-o", "--output", type=Path, default=None,
        help="Output Markdown file (default: <folder>/afo_report.md)",
    )
    parser.add_argument("-r", "--recursive", action="store_true", help="Scan subfolders recursively")
    parser.add_argument("--include-mdx", action="store_true", help="Include full MDX query text")
    parser.add_argument("--include-raw-xml", action="store_true", help="Append raw XML snippets (debug)")
    parser.add_argument("--title", default="SAP AFO Workbook Analysis Report", help="Report title")
    parser.add_argument("--no-summary", action="store_true", help="Skip the summary table")
    parser.add_argument("-v", "--verbose", action="store_true", help="Print per-file progress to stderr")
    parser.add_argument("-q", "--quiet", action="store_true", help="Suppress all stderr output")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    args = parser.parse_args(argv)

    if args.quiet:
        args.verbose = False

    folder: Path = args.folder
    if not folder.exists():
        print(f"Error: folder not found: {folder}", file=sys.stderr)
        return 1
    if not folder.is_dir():
        print(f"Error: not a directory: {folder}", file=sys.stderr)
        return 1

    output: Path = args.output or (folder / "afo_report.md")

    xlsx_files = scan_folder(folder, recursive=args.recursive)
    if not xlsx_files:
        if not args.quiet:
            print(f"No .xlsx files found in {folder}", file=sys.stderr)
        return 0

    if args.verbose:
        print(f"Found {len(xlsx_files)} workbook(s) in {folder}", file=sys.stderr)

    workbooks: list[WorkbookData] = []
    has_errors = False
    for xlsx_path in xlsx_files:
        wb = process_single(xlsx_path, verbose=args.verbose)
        workbooks.append(wb)
        if wb.parse_errors:
            has_errors = True

    report = build_report(
        workbooks,
        source_folder=folder,
        title=args.title,
        include_summary_table=not args.no_summary,
        include_raw_xml=args.include_raw_xml,
        include_mdx=args.include_mdx,
    )

    try:
        output.write_text(report, encoding="utf-8")
    except OSError as exc:
        print(f"Error: cannot write output file {output}: {exc}", file=sys.stderr)
        return 1

    if not args.quiet:
        print(f"Report written to: {output}", file=sys.stderr)

    return 2 if has_errors else 0


if __name__ == "__main__":
    sys.exit(main())
