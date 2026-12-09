from datetime import date, datetime
from pathlib import Path

import pandas as pd
import pytest

import checks
import data
import pipeline
from checks import Severity

ROOT = Path(__file__).resolve().parent.parent
CONFIG = data.load_bank_config(ROOT / "config" / "bank_codes.yml")
DICT = data.Dictionary(
    variable_labels={v: v for v in
                     ["resp_id", "wave_month", "int_date", "main_bank", "nps_rec", "weight"]},
    codes={},
)


def frame(rows):
    """rows: (resp_id, wave_month, main_bank, nps_rec)."""
    df = pd.DataFrame(rows, columns=["resp_id", "wave_month", "main_bank", "nps_rec"])
    df["int_date"] = [date(m // 100, m % 100, 14) for m in df["wave_month"]]
    df["weight"] = 1.0
    df["wave_month"] = df["wave_month"].astype("Int64")
    return df


def test_report_window_is_15_months():
    w = checks.report_window(202610)
    assert (w[0], w[-1], len(w)) == (202508, 202610, 15)


# --- C01 ---

def test_required_variables_pass():
    assert checks.check_required_variables(frame([(1, 202610, 1, 9)]), DICT).severity is Severity.PASS


def test_required_variables_missing_column_fails():
    r = checks.check_required_variables(frame([(1, 202610, 1, 9)]).drop(columns="weight"), DICT)
    assert r.severity is Severity.FAIL and "weight" in r.message


def test_required_variables_text_column_fails():
    df = frame([(1, 202610, 1, 9)]).assign(nps_rec="nine")
    r = checks.check_required_variables(df, DICT)
    assert r.severity is Severity.FAIL and "nps_rec" in r.message


# --- C02 ---

def test_report_month_missing_fails():
    r = checks.check_report_month_present(frame([(1, 202609, 1, 9)]), 202610, Path("x.sav"))
    assert r.severity is Severity.FAIL
    assert "October 2026" in r.message and "September 2026" in r.message


# --- C03 ---

def test_exact_duplicates_are_dropped_and_reported():
    df = frame([(1, 202610, 1, 9), (1, 202610, 1, 9), (2, 202610, 2, 5)])
    clean, r = checks.check_exact_duplicates(df, CONFIG)
    assert len(clean) == 2
    assert r.severity is Severity.FIXED
    assert r.message.startswith("1 interviews appeared twice") and "Corvale Bank 1" in r.message


def test_no_duplicates_passes():
    df = frame([(1, 202610, 1, 9), (2, 202610, 1, 9)])
    clean, r = checks.check_exact_duplicates(df, CONFIG)
    assert len(clean) == 2 and r.severity is Severity.PASS


# --- C04 ---

def test_conflicting_ids_in_window_fail():
    df = frame([(1, 202610, 1, 9), (1, 202610, 1, 3)])
    r = checks.check_conflicting_ids(df, 202610)
    assert r.severity is Severity.FAIL and "e.g. 1" in r.message


def test_conflicting_ids_outside_window_warn():
    df = frame([(1, 202301, 1, 9), (1, 202301, 1, 3), (2, 202610, 1, 9)])
    assert checks.check_conflicting_ids(df, 202610).severity is Severity.WARN


# --- check_data / log ---

def test_check_data_stops_after_missing_month():
    _, results = checks.check_data(frame([(1, 202609, 1, 9)]), None, DICT, CONFIG,
                                   202610, Path("x.sav"))
    assert [r.check_id for r in results] == ["C01", "C02"]
    assert checks.has_failures(results)


def test_format_log_says_build_stopped():
    results = [checks.CheckResult("C02", "report_month_present", Severity.FAIL, "msg", "act")]
    log = checks.format_log(results, month=202610, data_file=Path("x.sav"),
                            run_at=datetime(2026, 12, 9, 9, 0))
    assert "BUILD STOPPED" in log and "[FAIL] C02" in log and "What to do: act" in log


# --- real October data ---

@pytest.fixture(scope="module")
def october():
    if not list((ROOT / "data").glob("*.sav")) or not pipeline.DEFAULT_DICTIONARY.exists():
        pytest.skip("data/ or inputs/ not present (gitignored)")
    return pipeline.run_month(202610)


def test_october_duplicates_fixed(october):
    c03 = next(r for r in october.checks if r.check_id == "C03")
    assert c03.severity is Severity.FIXED
    assert c03.message.startswith("40 interviews") and "Corvale Bank 16" in c03.message
    assert (october.clean_df["wave_month"] == 202610).sum() == 450


# --- C05 / C06 (step 7) ---

from types import SimpleNamespace

META = SimpleNamespace(
    variable_value_labels={"main_bank": {1.0: "Corvale Bank", 4.0: "Kestrel Mutual",
                                         14.0: "Kestrel Bank"}},
    column_names_to_labels={},
)


def test_known_codes_pass():
    df = frame([(1, 202610, 1, 9), (2, 202610, 97, 9)])
    assert checks.check_unmapped_bank_codes(df, META, CONFIG, 202610).severity is Severity.PASS


def test_new_code_fails_and_spots_the_rename():
    df = frame([(1, 202609, 4, 9), (2, 202610, 14, 9), (3, 202610, 1, 9)])
    r = checks.check_unmapped_bank_codes(df, META, CONFIG, 202610)
    assert r.severity is Severity.FAIL
    assert "code 14, labelled 'Kestrel Bank'" in r.message
    assert "code 4 (Kestrel Mutual) fell from 1 to 0" in r.message
    assert "bank_codes.yml" in r.action


def test_new_code_outside_window_warns():
    df = frame([(1, 202301, 14, 9), (2, 202610, 1, 9)])
    assert checks.check_unmapped_bank_codes(df, META, CONFIG, 202610).severity is Severity.WARN


def test_label_drift():
    dictionary = data.Dictionary(
        variable_labels={"main_bank": "Q1", "nps_rec": "Q2", "sat_overall": "Q3"},
        codes={"main_bank": {1: "Corvale Bank", 4: "Kestrel Mutual"}},
    )
    meta = SimpleNamespace(
        variable_value_labels={"main_bank": {1.0: "Corvale", 4.0: "Kestrel Mutual"}},
        column_names_to_labels={"main_bank": "Q1", "nps_rec": "Q2", "sat_overall": "Q3 new"},
    )
    results = checks.check_label_drift(meta, dictionary)
    assert all(r.severity is Severity.WARN for r in results)
    messages = " ".join(r.message for r in results)
    assert "'Corvale' in the file but 'Corvale Bank'" in messages
    assert "wording of sat_overall" in messages
    assert len(results) == 2


def test_october_fails_on_kestrel(october):
    assert october.failed and october.report is None
    c05 = next(r for r in october.checks if r.check_id == "C05")
    assert c05.severity is Severity.FAIL
    assert "'Kestrel Bank'" in c05.message and "49 people in October 2026" in c05.message
    assert "code 4 (Kestrel Mutual) fell from 51 to 0" in c05.message


def test_september_still_builds():
    if not list((ROOT / "data").glob("*.sav")) or not pipeline.DEFAULT_DICTIONARY.exists():
        pytest.skip("data/ or inputs/ not present (gitignored)")
    run = pipeline.run_month(202609)
    assert not run.failed and run.report is not None
