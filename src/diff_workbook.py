"""Compare two report workbooks cell by cell: what was sent vs a rebuild.

    python src/diff_workbook.py SENT.xlsx REBUILT.xlsx [--out diff.txt]

Values only: this reads two finished workbooks and calculates nothing. Used
to answer "can we trust September?" by diffing the workbook sent to the
client against September rebuilt from the October delivery.

Exit codes: 0 identical, 1 differences found, 2 a file is missing.
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import openpyxl

# The blocks that carry figures, with their heading row and label column.
BLOCKS = {
    "Summary": "A4:H10",
    "Trend": "A4:N10",
}


@dataclass(frozen=True)
class CellDiff:
    sheet: str
    cell: str
    row_label: str
    column_label: str
    shipped: object
    rebuilt: object


def read_block(path: Path, sheet: str, cell_range: str) -> dict[str, object]:
    """Cell reference -> value for every cell in the range."""
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True)[sheet]
    return {c.coordinate: c.value for row in ws[cell_range] for c in row}


def _labels(block: dict[str, object], cell_range: str) -> tuple[dict[int, str], dict[str, str]]:
    """Row labels (column A) by row number, column headings (first row) by letter."""
    first = openpyxl.utils.cell.range_boundaries(cell_range)[1]
    rows, cols = {}, {}
    for ref, value in block.items():
        letter, row = openpyxl.utils.cell.coordinate_from_string(ref)
        if letter == "A":
            rows[row] = str(value)
        if row == first:
            cols[letter] = str(value)
    return rows, cols


def diff_workbooks(shipped: Path, rebuilt: Path) -> list[CellDiff]:
    diffs = []
    for sheet, cell_range in BLOCKS.items():
        old = read_block(shipped, sheet, cell_range)
        new = read_block(rebuilt, sheet, cell_range)
        rows, cols = _labels(new, cell_range)
        for ref, value in old.items():
            if value != new[ref]:
                letter, row = openpyxl.utils.cell.coordinate_from_string(ref)
                diffs.append(CellDiff(sheet, ref, rows.get(row, ""), cols.get(letter, ""),
                                      value, new[ref]))
    return diffs


def format_diff(diffs: list[CellDiff], shipped: Path, rebuilt: Path) -> str:
    lines = [f"Sent:    {shipped.name}", f"Rebuilt: {rebuilt}", ""]
    for sheet, cell_range in BLOCKS.items():
        sheet_diffs = [d for d in diffs if d.sheet == sheet]
        last_col = cell_range.split(":")[1][0]
        figure_cells = len(read_block(rebuilt, sheet, f"B5:{last_col}10"))
        lines.append(f"{sheet} ({cell_range}): {len(sheet_diffs)} cells differ "
                     f"of {figure_cells} figures.")
        by_column = Counter(d.column_label for d in sheet_diffs)
        _, cols = _labels(read_block(rebuilt, sheet, cell_range), cell_range)
        for letter, heading in cols.items():
            if letter != "A":
                lines.append(f"    {heading:<26} {by_column.get(heading, 0)} of 6 rows differ")
        lines.append("")
    lines.append("Every difference (sent -> rebuilt):")
    for d in diffs:
        lines.append(f"    {d.sheet:<8} {d.cell:<4} {d.row_label:<17} {d.column_label:<25} "
                     f"{d.shipped!s:>6} -> {d.rebuilt!s}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("shipped", type=Path, help="the workbook that was sent")
    p.add_argument("rebuilt", type=Path, help="the same month rebuilt by build_report.py")
    p.add_argument("--out", type=Path, help="also write the result to this file (UTF-8)")
    args = p.parse_args(argv)
    for path in (args.shipped, args.rebuilt):
        if not path.exists():
            print(f"ERROR: Not found: {path}", file=sys.stderr)
            return 2
    diffs = diff_workbooks(args.shipped, args.rebuilt)
    text = format_diff(diffs, args.shipped, args.rebuilt)
    print(text)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.exit(main())
