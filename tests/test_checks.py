from datetime import date, datetime
from pathlib import Path

import pandas as pd
import pytest

import checks
import data
import pipeline
from checks import Severity
from support import (LIVE_CONFIG_PATH, PRE_DECISION_CONFIG, have_supplied_files,
                     write_config)

ROOT = Path(__file__).resolve().parent.parent
# Most tests are about catching the Kestrel change, so they use the config
# as it stood before the decision (code 14 unknown).
CONFIG = PRE_DECISION_CONFIG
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
    assert "Checks:     The selected month has interviews" in log and "Result:     msg" in log


# --- real October data ---

@pytest.fixture(scope="module")
def october(tmp_path_factory):
    """October as it first arrived: before the Kestrel decision (run 1)."""
    if not have_supplied_files():
        pytest.skip("data/ or inputs/ not present (gitignored)")
    tmp = tmp_path_factory.mktemp("pre")
    return pipeline.run_month(202610, config_path=write_config(CONFIG, tmp / "bank_codes.yml"),
                              history_dir=tmp / "history")


@pytest.fixture(scope="module")
def october_resolved(tmp_path_factory):
    """October with the live config: Kestrel decision recorded (run 2)."""
    if not have_supplied_files():
        pytest.skip("data/ or inputs/ not present (gitignored)")
    return pipeline.run_month(202610, config_path=LIVE_CONFIG_PATH,
                              history_dir=tmp_path_factory.mktemp("post") / "history")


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


# --- C07-C12 (step 8) ---

CODES = data.Dictionary(
    variable_labels={},
    codes={"nps_rec": {**{i: "" for i in range(11)}, 99: "Don't know"},
           "sat_overall": {**{i: "" for i in range(1, 6)}, 99: "Don't know"},
           "region": {i: "" for i in range(1, 6)}},
)


def scored(rows):
    """rows: (wave_month, nps_rec, sat_overall, weight)."""
    df = frame([(i, m, 1, n) for i, (m, n, _, _) in enumerate(rows)])
    df["sat_overall"] = [s for _, _, s, _ in rows]
    df["weight"] = [w for *_, w in rows]
    df["region"] = 1.0
    return df


def test_score_ranges_pass():
    df = scored([(202610, 0, 1, 1.0), (202610, 10, 5, 1.0), (202610, 99, 99, 1.0)])
    assert checks.check_score_ranges(df, CODES, 202610).severity is Severity.PASS


@pytest.mark.parametrize("nps, sat", [(11, 4), (float("nan"), 4), (5, 0)])
def test_score_ranges_fail(nps, sat):
    df = scored([(202610, nps, sat, 1.0)])
    assert checks.check_score_ranges(df, CODES, 202610).severity is Severity.FAIL


def test_score_ranges_outside_window_warn():
    df = scored([(202301, 11, 4, 1.0), (202610, 5, 4, 1.0)])
    assert checks.check_score_ranges(df, CODES, 202610).severity is Severity.WARN


def test_other_codes():
    df = scored([(202610, 5, 4, 1.0)])
    assert checks.check_other_codes(df, CODES).severity is Severity.PASS
    df["region"] = 9.0
    r = checks.check_other_codes(df, CODES)
    assert r.severity is Severity.WARN and "region has unexpected codes 9" in r.message


@pytest.mark.parametrize("w", [0.0, -1.0, float("nan")])
def test_weights_valid_fail(w):
    df = scored([(202610, 5, 4, 1.0), (202610, 5, 4, w)])
    r = checks.check_weights_valid(df, 202610)
    assert r.severity is Severity.FAIL and r.message.startswith("1 interviews")


def test_weights_valid_pass():
    assert checks.check_weights_valid(scored([(202610, 5, 4, 0.5)]), 202610).severity is Severity.PASS


def test_weight_totals():
    ok = scored([(m, 5, 4, 1.0) for m in (202608, 202609, 202610) for _ in range(10)])
    assert checks.check_weight_totals(ok).severity is Severity.PASS
    ok.loc[ok["wave_month"] == 202610, "weight"] = 1.1
    r = checks.check_weight_totals(ok)
    assert r.severity is Severity.WARN and "October 2026 add up to 11.0" in r.message


def test_extreme_weights():
    assert checks.check_extreme_weights(scored([(202610, 5, 4, 1.0)])).severity is Severity.PASS
    r = checks.check_extreme_weights(scored([(202610, 5, 4, 1.0), (202610, 5, 4, 6.0)]))
    assert r.severity is Severity.WARN and "largest 6.00" in r.message


def test_interview_dates():
    df = scored([(202610, 5, 4, 1.0), (202610, 5, 4, 1.0)])
    assert checks.check_interview_dates(df).severity is Severity.PASS
    df.loc[1, "int_date"] = date(2026, 11, 2)
    r = checks.check_interview_dates(df)
    assert r.severity is Severity.WARN and "02 Nov 2026" in r.message


def test_october_values_weights_dates_clean(october):
    by_id = {r.check_id: r.severity for r in october.checks}
    for cid in ("C07", "C08", "C09", "C10", "C11", "C12"):
        assert by_id[cid] is Severity.PASS, cid


# --- C13-C15, C17 (step 9) ---

def months_frame(sizes):
    """sizes: {month: rows}; everyone Corvale with score 9."""
    rows, i = [], 0
    for m, n in sizes.items():
        for _ in range(n):
            rows.append((i, m, 1, 9))
            i += 1
    return frame(rows)


def test_month_coverage_pass():
    df = months_frame({202608: 1, 202609: 1, 202610: 1})
    assert checks.check_month_coverage(df, 202610).severity is Severity.PASS


def test_month_coverage_gap_in_window_fails():
    r = checks.check_month_coverage(months_frame({202608: 1, 202610: 1}), 202610)
    assert r.severity is Severity.FAIL and "September 2026" in r.message


def test_month_coverage_old_gap_warns():
    r = checks.check_month_coverage(months_frame({202301: 1, 202508: 1, 202509: 1, 202510: 1,
                                                  202511: 1, 202512: 1, 202601: 1, 202602: 1,
                                                  202603: 1, 202604: 1, 202605: 1, 202606: 1,
                                                  202607: 1, 202608: 1, 202609: 1, 202610: 1}),
                                    202610)
    assert r.severity is Severity.WARN


def test_month_sizes():
    assert checks.check_month_sizes(
        months_frame({202608: 100, 202609: 100, 202610: 104})).severity is Severity.PASS
    r = checks.check_month_sizes(months_frame({202608: 100, 202609: 100, 202610: 110}))
    assert r.severity is Severity.WARN and "October 2026 has 110" in r.message


def test_brand_presence_vanished_fails():
    df = frame([(i, 202609, 4, 9) for i in range(30)] + [(100, 202610, 1, 9)])
    r = checks.check_brand_presence(df, CONFIG, 202610)
    assert r.severity is Severity.FAIL
    assert "Kestrel Mutual had 30 respondents in September 2026 and 0" in r.message


def test_brand_presence_halved_warns():
    df = frame([(i, 202609, 4, 9) for i in range(40)] + [(100 + i, 202610, 4, 9) for i in range(19)])
    assert checks.check_brand_presence(df, CONFIG, 202610).severity is Severity.WARN


def test_brand_presence_small_bases_ignored():
    df = frame([(i, 202609, 4, 9) for i in range(29)] + [(100, 202610, 1, 9)])
    assert checks.check_brand_presence(df, CONFIG, 202610).severity is Severity.PASS


def test_dont_know_rate():
    prev = [(i, m, 1, 99 if i % 20 == 0 else 9) for m in (202607, 202608, 202609)
            for i in range(m * 100, m * 100 + 20)]
    ok = frame(prev + [(i, 202610, 1, 9) for i in range(20)])
    assert checks.check_dont_know_rate(ok, 202610).severity is Severity.PASS
    spike = frame(prev + [(i, 202610, 1, 99 if i < 5 else 9) for i in range(20)])
    r = checks.check_dont_know_rate(spike, 202610)
    assert r.severity is Severity.WARN and "25.0% in October 2026" in r.message


def test_october_fails_brand_presence_for_kestrel(october):
    c15 = next(r for r in october.checks if r.check_id == "C15")
    assert c15.severity is Severity.FAIL
    assert "Kestrel Mutual had 51 respondents in September 2026 and 0" in c15.message
    by_id = {r.check_id: r.severity for r in october.checks}
    assert all(by_id[c] is Severity.PASS for c in ("C13", "C14", "C17"))


# --- C16 / C18 (step 12) ---

import dataclasses

import calculations as calc


def test_trend_pool_complete_pass():
    df = frame([(i, m, 1, 9) for i, m in enumerate([202608, 202609, 202610])])
    assert checks.check_trend_pool_complete(df, CONFIG, 202610).severity is Severity.PASS


def test_trend_pool_partial_fails():
    # Kestrel present Aug and Sep, gone in Oct (moved to an unlisted code).
    df = frame([(1, 202608, 4, 9), (2, 202609, 4, 9), (3, 202610, 14, 9)])
    r = checks.check_trend_pool_complete(df, CONFIG, 202610)
    assert r.severity is Severity.FAIL
    assert "Kestrel Mutual to Oct-26 pools only 2 of 3 months (October 2026 has none)" in r.message


def test_october_fails_trend_pool_for_kestrel(october):
    c16 = next(r for r in october.checks if r.check_id == "C16")
    assert c16.severity is Severity.FAIL
    assert "Kestrel Mutual to Oct-26 pools only 2 of 3 months" in c16.message
    assert "Kestrel Mutual to Nov-26" not in c16.message  # only periods in this report


@pytest.fixture(scope="module")
def september():
    if not list((ROOT / "data").glob("*.sav")) or not pipeline.DEFAULT_DICTIONARY.exists():
        pytest.skip("data/ or inputs/ not present (gitignored)")
    return pipeline.run_month(202609)


def test_september_arithmetic_passes(september):
    c18 = next(r for r in september.checks if r.check_id == "C18")
    assert c18.severity is Severity.PASS


def test_corrupted_report_fails_arithmetic(september):
    report = september.report
    row = report.summary[0]
    bad = dataclasses.replace(row, nps=dataclasses.replace(row.nps, passives=row.nps.passives + 1))
    corrupted = dataclasses.replace(report, summary=(bad,) + report.summary[1:])
    r = checks.check_arithmetic(corrupted, september.clean_df, CONFIG)
    assert r.severity is Severity.FAIL
    assert "Corvale Bank: Promoters + Passives + Detractors = 101.0" in r.message
    assert "fault in the report code" in r.message


def test_bases_not_adding_up_fails_arithmetic(september):
    report = september.report
    row = report.summary[0]
    small = dataclasses.replace(row, nps=dataclasses.replace(row.nps, base=29))
    corrupted = dataclasses.replace(report, summary=(small,) + report.summary[1:])
    r = checks.check_arithmetic(corrupted, september.clean_df, CONFIG)
    assert r.severity is Severity.FAIL
    assert "don't add up to the Total market base" in r.message


def test_failed_arithmetic_hides_figures(monkeypatch):
    if not list((ROOT / "data").glob("*.sav")) or not pipeline.DEFAULT_DICTIONARY.exists():
        pytest.skip("data/ or inputs/ not present (gitignored)")
    failing = checks.CheckResult("C18", "arithmetic", Severity.FAIL, "boom", "fix")
    monkeypatch.setattr(checks, "check_report", lambda *a: [failing])
    run = pipeline.run_month(202609)
    assert run.failed and run.report is None


# --- C19 history (step 13) ---

def history_frame(oct_score=9):
    return frame([(1, 202608, 1, 9), (2, 202609, 1, 9), (3, 202609, 2, 5),
                  (4, 202610, 1, oct_score)])


def test_history_no_baseline_warns(tmp_path):
    r = checks.check_history_moved(history_frame(), tmp_path)
    assert r.severity is Severity.WARN and "No earlier delivery" in r.message


def test_history_unchanged_passes(tmp_path):
    sep_delivery = history_frame().query("wave_month <= 202609")
    checks.write_snapshot(sep_delivery, tmp_path)
    assert (tmp_path / "202609.json").exists()
    assert checks.check_history_moved(history_frame(), tmp_path).severity is Severity.PASS


def test_history_changed_answer_warns(tmp_path):
    checks.write_snapshot(history_frame().query("wave_month <= 202609"), tmp_path)
    moved = history_frame()
    moved.loc[moved["resp_id"] == 3, "nps_rec"] = 10  # a September answer changed
    r = checks.check_history_moved(moved, tmp_path)
    assert r.severity is Severity.WARN
    assert "September 2026 has changed answers or weights" in r.message
    assert "August 2026" not in r.message


def test_history_row_count_change_warns(tmp_path):
    checks.write_snapshot(history_frame().query("wave_month <= 202609"), tmp_path)
    fewer = history_frame().query("resp_id != 3")
    r = checks.check_history_moved(fewer, tmp_path)
    assert "September 2026 went from 2 to 1 interviews" in r.message


def test_history_ignores_same_delivery_snapshot(tmp_path):
    checks.write_snapshot(history_frame(), tmp_path)  # 202610.json: this delivery
    r = checks.check_history_moved(history_frame(oct_score=0), tmp_path)
    assert "No earlier delivery" in r.message


def test_fingerprint_ignores_row_order():
    df = history_frame()
    assert checks.fingerprint_months(df) == checks.fingerprint_months(df.iloc[::-1])


# --- C20 (step 14) ---

def test_provisional_mapping():
    brands = tuple(
        dataclasses.replace(b, codes=(4, 14), provisional="rebrand, pending sign-off")
        if b.name == "Kestrel Mutual" else dataclasses.replace(b, provisional=None)
        for b in CONFIG.brands
    )
    pending = dataclasses.replace(CONFIG, brands=brands)
    r = checks.check_provisional_mapping(pending)
    assert r.severity is Severity.WARN
    assert "Kestrel Mutual includes codes 4, 14 on a provisional basis" in r.message
    confirmed = dataclasses.replace(pending, brands=tuple(
        dataclasses.replace(b, provisional=None) for b in brands))
    assert checks.check_provisional_mapping(confirmed).severity is Severity.PASS


def test_arithmetic_allows_rounding_gap_of_exactly_tolerance(september):
    # Real case from October: P 43.4, D 27.8, printed NPS 15.7 (from unrounded).
    assert checks.report._off(15.7, 43.4 - 27.8, checks.report.NPS_TOLERANCE) is False
    assert checks.report._off(15.8, 43.4 - 27.8, checks.report.NPS_TOLERANCE) is True


def test_october_builds_after_kestrel_decision(october_resolved):
    assert not october_resolved.failed and october_resolved.report is not None
    by_id = {r.check_id: r.severity for r in october_resolved.checks}
    assert by_id["C03"] is Severity.FIXED
    assert by_id["C20"] is Severity.WARN  # provisional until confirmed
    assert by_id["C19"] is Severity.WARN  # no earlier delivery on record
    for cid in ("C05", "C15", "C16", "C18"):
        assert by_id[cid] is Severity.PASS, cid
