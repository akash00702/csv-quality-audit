# CSV Quality Audit

A dependency-free Python CLI for validating tabular data before ETL, analytics, or data-mining tasks. It reads a local CSV file without changing it and produces a machine-readable JSON quality report.

## Features
- Checks nonempty, unique column headers.
- Counts data records with incorrect column counts.
- Finds exact duplicate records after trimming whitespace.
- Reports missing values and nonblank distinct values per column.
- Lets users mark columns as required.
- Supports a nonzero quality-gate exit status for automated pipelines.

## Quick start

Requires Python 3.10 or later. No installation or credentials needed.

```bash
python audit.py sample.csv --required id --required name --fail-on-issues
python -m unittest discover -s tests -v
```

The included synthetic sample contains a duplicated record, missing name, and a row of incorrect width. Its audit reports four records, three valid-width records, one invalid-width record, one duplicate and one record missing a required field.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | Audit completed (quality gate passed or not requested) |
| 1 | Invalid input, unreadable file, or malformed CSV |
| 2 | Quality issues found with `--fail-on-issues` |

The `passed` field is false whenever an incorrect-width row, duplicate record or missing required value is found. Optional-column blanks are informational. Header errors are reported separately to standard error. The output contains aggregate counts, never original cell values.

## Design notes and limitations

Input is UTF-8 (with optional BOM). CSV parsing supports standard quoted commas and quoted newlines; empty physical lines are ignored by Python's CSV parser. Whitespace is trimmed for comparisons, which remain case-sensitive. Statistics exclude incorrect-width records. Exact duplicate and distinct-value tracking holds unique records and cell values in memory; for very large datasets use a database-backed or approximate implementation. No external service is used.

## AI disclosure

This original portfolio project was developed with AI assistance. Validate the quality rules against your dataset before production use.
