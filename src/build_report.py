"""Build the monthly workbook from the Fieldline .sav.

    python src/build_report.py                  # latest month in the file
    python src/build_report.py --month 2026-10

Thin by design: checks and figures come from pipeline.run_month; this file
writes the check log and places the printed values into the template's cells.

Exit codes: 0 built, 1 a check failed (no workbook written), 2 missing input file.
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import openpyxl

import calculations
import checks
import data
import pipeline
from data import Month

ROOT = pipeline.ROOT
DEFAULT_CONFIG = pipeline.DEFAULT_CONFIG
DEFAULT_TEMPLATE = ROOT / "inputs" / "Corvale NPS Tracker - TEMPLATE.xlsx"
DEFAULT_OUT = ROOT / "output"

# Template cells (recorded from the template; see docs/PLAN.md section 1).
SUMMARY_SHEET = "Summary"
SUMMARY_HEADER = "A2"
SUMMARY_FIRST_ROW = 5  # rows 5-10: five brands then Total market
SUMMARY_LABEL_COL = 1  # A
SUMMARY_FIRST_FIGURE_COL = 2  # B..H


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--month", type=data.parse_month,
                   help="report month, e.g. 2026-10 (default: latest in the file)")
    p.add_argument("--data", type=Path,
                   help="the .sav file (default: newest .sav in data/)")
    p.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    p.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    p.add_argument("--out", type=Path, default=DEFAULT_OUT,
                   help="folder for the workbook (default: output/)")
    return p.parse_args(argv)


def output_name(month: Month) -> str:
    """'Corvale NPS Tracker - Sep 2026.xlsx', matching the file sent in September."""
    return f"Corvale NPS Tracker - {data.month_long(month)[:3]} {month // 100}.xlsx"


def write_workbook(report: calculations.Report, template: Path, out_path: Path) -> Path:
    """Fill a copy of the template with the report's printed values."""
    wb = openpyxl.load_workbook(template)
    ws = wb[SUMMARY_SHEET]
    ws[SUMMARY_HEADER] = report.header_label()
    frame = report.summary_frame()
    for i, (label, values) in enumerate(frame.iterrows()):
        row = SUMMARY_FIRST_ROW + i
        ws.cell(row=row, column=SUMMARY_LABEL_COL, value=label)
        for j, value in enumerate(values):
            ws.cell(row=row, column=SUMMARY_FIRST_FIGURE_COL + j, value=value)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return out_path


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if not args.template.exists():
            raise FileNotFoundError(f"Not found: {args.template}")
        run = pipeline.run_month(args.month, args.data, config_path=args.config)
    except (FileNotFoundError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

    args.out.mkdir(parents=True, exist_ok=True)
    log = checks.format_log(run.checks, month=run.month, data_file=run.data_file,
                            run_at=datetime.now())
    log_path = args.out / f"checks_{run.month}.txt"
    log_path.write_text(log, encoding="utf-8")
    print(log)
    print(f"Check log: {log_path}")

    workbook = args.out / output_name(run.month)
    if run.failed:
        # Never leave an earlier, unchecked workbook for this month lying around.
        workbook.unlink(missing_ok=True)
        print("ERROR: a check failed, so no workbook was written. See the log above.",
              file=sys.stderr)
        return 1

    print(f"Wrote {write_workbook(run.report, args.template, workbook)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
