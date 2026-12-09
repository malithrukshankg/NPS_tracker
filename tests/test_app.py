from pathlib import Path

import openpyxl
import pytest
from streamlit.testing.v1 import AppTest

import build_report
import pipeline
from support import PRE_DECISION_CONFIG, have_supplied_files, write_config

APP = str(Path(__file__).resolve().parent.parent / "src" / "app.py")

pytestmark = pytest.mark.skipif(not have_supplied_files(),
                                reason="data/ or inputs/ not present (gitignored)")


def run_app():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    assert not at.exception, at.exception
    return at


def test_app_shows_october_figures_matching_the_workbook(tmp_path):
    at = run_app()
    assert at.selectbox[0].value == 202610  # latest month first
    assert not at.error
    checks_df, summary = at.dataframe[0].value, at.dataframe[1].value
    assert "C20 provisional_mapping" in set(checks_df["Check"])
    assert at.subheader[0].value == "Checks for October 2026"
    assert at.subheader[1].value == "Data month: October 2026"

    # Same figures as the workbook, cell for cell.
    assert build_report.main(["--month", "2026-10", "--out", str(tmp_path)]) == 0
    ws = openpyxl.load_workbook(tmp_path / "Corvale NPS Tracker - Oct 2026.xlsx")["Summary"]
    workbook = [[c.value for c in row] for row in ws["B5:H10"]]
    assert summary.values.tolist() == workbook


def test_app_shows_failures_in_place_of_figures(tmp_path, monkeypatch):
    # The config as October arrived, before the Kestrel decision.
    monkeypatch.setattr(pipeline, "DEFAULT_CONFIG",
                        write_config(PRE_DECISION_CONFIG, tmp_path / "bank_codes.yml"))
    at = run_app()
    assert len(at.dataframe) == 1  # the checks table only: no figures
    errors = " ".join(e.value for e in at.error)
    assert "no figures are shown for October 2026" in errors
    assert "C05 unmapped_bank_codes" in errors and "Kestrel Bank" in errors
    assert "C15 brand_presence" in errors and "C16 trend_pool_complete" in errors


def test_every_check_has_a_description():
    import checks
    run = pipeline.run_month(202610)
    missing = [r.check_id for r in run.checks if checks.describe(r.check_id) is None]
    assert not missing


def test_september_still_viewable(tmp_path):
    at = run_app()
    at.selectbox[0].set_value(202609).run()
    assert not at.error
    assert at.subheader[0].value == "Checks for September 2026"
    assert at.dataframe[1].value.loc["Corvale Bank", "NPS"] == 21.1
