from pathlib import Path

import openpyxl
import pytest

import build_report

ROOT = Path(__file__).resolve().parent.parent


def test_output_name():
    assert build_report.output_name(202609) == "Corvale NPS Tracker - Sep 2026.xlsx"


def test_september_workbook_end_to_end(tmp_path):
    if not list((ROOT / "data").glob("*.sav")) or not build_report.DEFAULT_TEMPLATE.exists():
        pytest.skip("data/ or inputs/ not present (gitignored)")
    assert build_report.main(["--month", "2026-09", "--out", str(tmp_path)]) == 0
    ws = openpyxl.load_workbook(tmp_path / "Corvale NPS Tracker - Sep 2026.xlsx")["Summary"]
    assert ws["A2"].value == "Data month: September 2026"
    assert [c.value for c in ws["A5:H5"][0]] == [
        "Corvale Bank", 111, 45.9, 29.4, 24.7, 21.1, -3.8, 69.7,
    ]
    assert ws["A13"].value.startswith("Weighted.")  # template footer kept


def test_missing_input_exits_2(tmp_path):
    assert build_report.main(["--config", str(tmp_path / "nope.yml")]) == 2


def test_september_trend_sheet(tmp_path):
    if not list((ROOT / "data").glob("*.sav")) or not build_report.DEFAULT_TEMPLATE.exists():
        pytest.skip("data/ or inputs/ not present (gitignored)")
    assert build_report.main(["--month", "2026-09", "--out", str(tmp_path)]) == 0
    ws = openpyxl.load_workbook(tmp_path / "Corvale NPS Tracker - Sep 2026.xlsx")["Trend"]
    assert ws["A2"].value == "Periods ending: September 2026"
    assert (ws["B4"].value, ws["N4"].value) == ("3m to Sep-25", "3m to Sep-26")
    assert ws["N5"].value == 24.2  # Corvale, spec-correct
    assert ws["A13"].value.startswith("Weighted NPS")  # template footer kept
    assert all(c.value != "<3m to>" for c in ws[4])  # no placeholder left


def test_snapshot_written_only_after_good_build(tmp_path):
    if not list((ROOT / "data").glob("*.sav")) or not build_report.DEFAULT_TEMPLATE.exists():
        pytest.skip("data/ or inputs/ not present (gitignored)")
    from support import PRE_DECISION_CONFIG, write_config
    pre = write_config(PRE_DECISION_CONFIG, tmp_path / "bank_codes.yml")
    assert build_report.main(["--month", "2026-10", "--out", str(tmp_path),
                              "--config", str(pre)]) == 1
    assert not (tmp_path / "history").exists()
    # Rebuilding an older month doesn't sign off the October delivery.
    assert build_report.main(["--month", "2026-09", "--out", str(tmp_path)]) == 0
    assert not (tmp_path / "history").exists()


def test_october_builds_with_decision_and_saves_history(tmp_path):
    if not list((ROOT / "data").glob("*.sav")) or not build_report.DEFAULT_TEMPLATE.exists():
        pytest.skip("data/ or inputs/ not present (gitignored)")
    assert build_report.main(["--month", "2026-10", "--out", str(tmp_path)]) == 0
    ws = openpyxl.load_workbook(tmp_path / "Corvale NPS Tracker - Oct 2026.xlsx")["Summary"]
    kestrel = [c.value for c in ws["A8:H8"][0]]
    assert kestrel[0] == "Kestrel Mutual" and "*" not in kestrel
    assert (tmp_path / "history" / "202610.json").exists()
