"""Inspect CSV structure and report data quality issues without modifying input."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import TextIO


def audit(stream: TextIO, required: tuple[str, ...] = ()) -> dict:
    """Return a deterministic audit: header, row counts, duplicates, and column statistics."""
    reader = csv.reader(stream, strict=True)
    try:
        headers = next(reader)
    except StopIteration as exc:
        raise ValueError("CSV must contain a header row") from exc

    headers = [item.strip() for item in headers]
    if not headers or any(not name for name in headers):
        raise ValueError("Column names must be non-empty")
    if len(set(headers)) != len(headers):
        raise ValueError("Column names must be unique")
    unknown = set(required) - set(headers)
    if unknown:
        raise ValueError("Required columns not found: " + ", ".join(sorted(unknown)))

    required_set = set(required)
    blank = Counter()
    duplicates = 0
    invalid_width = 0
    incomplete_required = 0
    total = 0
    valid = 0
    seen: set[tuple[str, ...]] = set()
    distinct = [set() for _ in headers]

    for row in reader:
        total += 1
        if len(row) != len(headers):
            invalid_width += 1
            continue
        valid += 1
        normalized = tuple(cell.strip() for cell in row)
        if normalized in seen:
            duplicates += 1
        else:
            seen.add(normalized)
        required_missing = False
        for index, (name, value) in enumerate(zip(headers, normalized)):
            if value:
                distinct[index].add(value)
            else:
                blank[name] += 1
                if name in required_set:
                    required_missing = True
        if required_missing:
            incomplete_required += 1

    return {
        "rows": total,
        "valid_width_rows": valid,
        "invalid_width_rows": invalid_width,
        "duplicate_rows": duplicates,
        "rows_missing_required": incomplete_required,
        "columns": [
            {"name": name, "required": name in required_set, "blank": blank[name],
             "distinct_nonblank": len(distinct[index])}
            for index, name in enumerate(headers)
        ],
        "passed": invalid_width == 0 and duplicates == 0 and incomplete_required == 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 CSV file, optionally with BOM")
    parser.add_argument("--required", action="append", default=[], metavar="COLUMN",
                        help="Require nonblank values in this column; repeat for more columns")
    parser.add_argument("--fail-on-issues", action="store_true",
                        help="Exit with status 2 if the quality report fails")
    args = parser.parse_args(argv)

    try:
        with args.input.open(encoding="utf-8-sig", newline="") as stream:
            report = audit(stream, tuple(args.required))
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        print(f"Audit error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 2 if args.fail_on_issues and not report["passed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
