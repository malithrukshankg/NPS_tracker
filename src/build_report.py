"""Build the monthly workbook from the Fieldline .sav.

    python src/build_report.py                  # latest month in the file
    python src/build_report.py --month 2026-10

Thin by design: every figure comes from calculations.compute_report; this
file only places the printed values into the template's cells.

Exit codes: 0 built, 1 data problem (nothing written), 2 missing input file.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import openpyxl

import calculations
import data
from data import Month

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = ROOT / "data"
DEFAULT_CONFIG = ROOT / "config" / "bank_codes.yml"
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
        data_path = args.data or data.find_data_file(DEFAULT_DATA_DIR)
        for path in (data_path, args.config, args.template):
            if not Path(path).exists():
                raise FileNotFoundError(f"Not found: {path}")
        df, _meta = data.load_sav(data_path)
        config = data.load_bank_config(args.config)
    except (FileNotFoundError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

    months = data.available_months(df)
    month = args.month or months[-1]
    # Placeholder until the checks arrive (step 6, C02).
    if month not in months:
        print(f"ERROR: no interviews for {data.month_long(month)} in {data_path.name}.",
              file=sys.stderr)
        return 1

    report = calculations.compute_report(df, config, month)
    out = write_workbook(report, args.template, args.out / output_name(month))
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
