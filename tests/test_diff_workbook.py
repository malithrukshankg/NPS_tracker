from pathlib import Path

import openpyxl
import pytest

import build_report
import diff_workbook

ROOT = Path(__file__).resolve().parent.parent
SENT = ROOT / "inputs" / "Corvale NPS Tracker - Sep 2026 (sent to client).xlsx"


def make_workbook(path, change=None):
    """A copy of the template with every figure set to 1, optionally one cell changed."""
    wb = openpyxl.load_workbook(build_report.DEFAULT_TEMPLATE)
    for sheet, last in (("Summary", "H"), ("Trend", "N")):
        for row in wb[sheet][f"B5:{last}10"]:
            for c in row:
                c.value = 1
    if change:
        sheet, ref, value = change
        wb[sheet][ref] = value
    wb.save(path)
    return path


@pytest.fixture
def template_present():
    if not build_report.DEFAULT_TEMPLATE.exists():
        pytest.skip("inputs/ is gitignored")


def test_identical_workbooks(tmp_path, template_present):
    a = make_workbook(tmp_path / "a.xlsx")
    b = make_workbook(tmp_path / "b.xlsx")
    assert diff_workbook.diff_workbooks(a, b) == []
    assert diff_workbook.main([str(a), str(b)]) == 0


def test_one_changed_cell_is_labelled(tmp_path, template_present):
    a = make_workbook(tmp_path / "a.xlsx")
    b = make_workbook(tmp_path / "b.xlsx", change=("Summary", "F5", 21.1))
    [d] = diff_workbook.diff_workbooks(a, b)
    assert (d.sheet, d.cell, d.row_label, d.column_label) == ("Summary", "F5", "Corvale Bank", "NPS")
    assert (d.shipped, d.rebuilt) == (1, 21.1)
    assert diff_workbook.main([str(a), str(b)]) == 1


def test_missing_file_exits_2(tmp_path):
    assert diff_workbook.main([str(tmp_path / "x.xlsx"), str(tmp_path / "y.xlsx")]) == 2


def test_september_sent_vs_rebuilt(tmp_path):
    if not SENT.exists() or not list((ROOT / "data").glob("*.sav")):
        pytest.skip("inputs/ or data/ not present (gitignored)")
    assert build_report.main(["--month", "2026-09", "--out", str(tmp_path)]) == 0
    diffs = diff_workbook.diff_workbooks(SENT, tmp_path / "Corvale NPS Tracker - Sep 2026.xlsx")
    by_cell = {(d.sheet, d.cell): d for d in diffs}
    corvale = by_cell[("Summary", "F5")]
    assert (corvale.shipped, corvale.rebuilt) == (13.3, 21.1)
    assert not any(d.column_label == "Satisfied %" for d in diffs)  # Q3 was right
    assert sum(d.sheet == "Trend" for d in diffs) == 78  # every trend cell
    assert (by_cell[("Trend", "N5")].shipped, by_cell[("Trend", "N5")].rebuilt) == (16.9, 24.2)
    assert not any(d.cell.startswith("A") or d.cell.endswith("4") for d in diffs)  # layout same
