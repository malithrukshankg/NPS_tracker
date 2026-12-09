from pathlib import Path

import pandas as pd
import pytest

import calculations as calc
import data
from support import PRE_DECISION_CONFIG

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CONFIG = ROOT / "config" / "bank_codes.yml"


@pytest.fixture(scope="module")
def config():
    return data.load_bank_config(CONFIG)


@pytest.fixture(scope="module")
def df():
    if not list(DATA_DIR.glob("*.sav")):
        pytest.skip("supplied .sav not present (data/ is gitignored)")
    frame, _ = data.load_sav(data.find_data_file(DATA_DIR))
    return frame


def frame(rows, month=202609):
    """rows: (main_bank, nps_rec, sat_overall, weight)."""
    return pd.DataFrame(
        rows, columns=["main_bank", "nps_rec", "sat_overall", "weight"]
    ).assign(wave_month=month)


# --- real data: September 2026, spec-correct (CLAUDE.md finding 3) ---------

def test_corvale_september_matches_spec(df, config):
    rows = {r.label: r for r in calc.compute_summary(df, config, 202609)}
    shown = rows["Corvale Bank"].display()
    assert shown["Base (n)"] == 111
    assert shown["Promoters %"] == 45.9
    assert shown["Passives %"] == 29.4
    assert shown["Detractors %"] == 24.7
    assert shown["NPS"] == 21.1
    assert shown["Satisfied %"] == 69.7


def test_september_total_excludes_dont_know(df, config):
    rows = {r.label: r for r in calc.compute_summary(df, config, 202609)}
    # The shipped report used 450, i.e. kept don't-knows in the base.
    assert rows[calc.TOTAL_LABEL].nps.base < 450


def test_summary_rows_in_report_order(df, config):
    labels = [r.label for r in calc.compute_summary(df, config, 202609)]
    assert labels == [b.name for b in config.brands] + [calc.TOTAL_LABEL]


def test_first_month_has_blank_change(df, config):
    rows = calc.compute_summary(df, config, 202507)
    assert all(r.display()["Change vs previous month"] is None for r in rows)


# --- synthetic frames ------------------------------------------------------

def test_dont_know_left_out_of_base_and_figures():
    r = calc.nps(frame([(1, 10, 4, 1.0), (1, 0, 4, 1.0), (1, 99, 4, 1.0)]))
    assert r.base == 2
    assert (r.promoters, r.passives, r.detractors, r.nps) == (50.0, 0.0, 50.0, 0.0)


def test_satisfied_leaves_out_dont_know():
    r = calc.satisfied(frame([(1, 5, 5, 1.0), (1, 5, 1, 1.0), (1, 5, 99, 1.0)]))
    assert (r.base, r.satisfied) == (2, 50.0)


def test_weighting_changes_the_percentages():
    r = calc.nps(frame([(1, 10, 4, 3.0), (1, 0, 4, 1.0)]))
    assert r.base == 2  # base stays unweighted
    assert (r.promoters, r.detractors) == (75.0, 25.0)


def test_bands_cover_every_score():
    r = calc.nps(frame([(1, s, 4, 1.0) for s in range(11)]))
    assert r.promoters + r.passives + r.detractors == pytest.approx(100)
    assert r.passives == pytest.approx(200 / 11)


@pytest.mark.parametrize("base, expected", [(29, "*"), (30, 33.3)])
def test_suppression_at_30(base, expected):
    assert calc.show(100 / 3, base) == expected


def test_empty_row_is_suppressed_not_an_error():
    r = calc.nps(frame([]))
    assert r.base == 0
    assert calc.show(r.nps, r.base) == "*"


@pytest.mark.parametrize("x, expected", [
    (0.05, 0.1), (-0.05, -0.1), (0.25, 0.3), (2.675, 2.7), (21.14, 21.1),
])
def test_round_half_away_from_zero(x, expected):
    assert calc.round1(x) == expected


def test_total_market_includes_unmapped_codes():
    config = PRE_DECISION_CONFIG  # code 14 not yet in any row
    df = frame([(1, 10, 4, 1.0), (14, 0, 4, 1.0), (97, 8, 4, 1.0)])
    masks = calc.row_masks(df, config)
    assert masks[calc.TOTAL_LABEL].sum() == 3
    assert sum(masks[b.name].sum() for b in config.brands) == 1


def _row(n_this, n_prev):
    this = calc.NpsResult(n_this, 50.0, 30.0, 20.0)
    prev = calc.NpsResult(n_prev, 40.0, 30.0, 30.0)
    return calc.SummaryRow("X", this, calc.SatResult(n_this, 60.0), prev)


def test_change_uses_unrounded_nps():
    assert _row(100, 100).display()["Change vs previous month"] == 20.0


@pytest.mark.parametrize("n_this, n_prev", [(29, 100), (100, 29)])
def test_change_suppressed_if_either_base_small(n_this, n_prev):
    assert _row(n_this, n_prev).display()["Change vs previous month"] == "*"


def test_compute_summary_change_against_previous_month(config):
    sep = frame([(1, 10, 4, 1.0)] * 30 + [(1, 0, 4, 1.0)] * 30, month=202609)
    oct_ = frame([(1, 10, 4, 1.0)] * 45 + [(1, 0, 4, 1.0)] * 15, month=202610)
    rows = calc.compute_summary(pd.concat([sep, oct_]), config, 202610)
    corvale = rows[0].display()
    assert corvale["NPS"] == 50.0
    assert corvale["Change vs previous month"] == 50.0
    assert rows[1].display()["Change vs previous month"] == "*"  # Northgate: empty


# --- Report and Summary frame (step 4) -------------------------------------

TEMPLATE = ROOT / "inputs" / "Corvale NPS Tracker - TEMPLATE.xlsx"


@pytest.fixture(scope="module")
def template_summary():
    if not TEMPLATE.exists():
        pytest.skip("inputs/ is gitignored")
    import openpyxl
    return openpyxl.load_workbook(TEMPLATE)["Summary"]


def test_summary_frame_matches_template_layout(df, config, template_summary):
    frame_ = calc.compute_report(df, config, 202609).summary_frame()
    headers = [c.value for c in template_summary["B4:H4"][0]]
    labels = [row[0].value for row in template_summary["A5:A10"]]
    assert list(frame_.columns) == headers
    assert list(frame_.index) == labels


def test_summary_frame_holds_printed_values(df, config):
    report = calc.compute_report(df, config, 202609)
    corvale = report.summary_frame().loc["Corvale Bank"]
    assert corvale["Base (n)"] == 111 and isinstance(corvale["Base (n)"], int)
    assert corvale["NPS"] == 21.1


def test_suppressed_cells_stay_as_star(df):
    # Before the code-14 decision, October Kestrel has base 0.
    frame_ = calc.compute_report(df, PRE_DECISION_CONFIG, 202610).summary_frame()
    row = frame_.loc["Kestrel Mutual"]
    assert row["Base (n)"] == 0
    assert (row.drop("Base (n)") == "*").all()


def test_kestrel_reported_after_decision(df, config):
    # Live config joins code 14: the Kestrel row has a real base again.
    row = calc.compute_report(df.drop_duplicates(), config, 202610).summary_frame()
    assert row.loc["Kestrel Mutual", "Base (n)"] >= 30


def test_header_shows_data_month(df, config):
    assert calc.compute_report(df, config, 202609).header_label() == (
        "Data month: September 2026"
    )


# --- Trend (step 10) ---------------------------------------------------------

SEP_FILE = ROOT / "inputs" / "Corvale NPS Tracker - Sep 2026 (sent to client).xlsx"


def test_corvale_trend_to_sep26_matches_spec(df, config):
    report = calc.compute_report(df, config, 202609)
    # The shipped report printed 16.9 (don't-know counted as detractor).
    assert report.trend_frame().loc["Corvale Bank", "3m to Sep-26"] == 24.2


def test_trend_headers(df, config):
    report = calc.compute_report(df, config, 202609)
    cols = report.trend_columns()
    assert (cols[0], cols[-1], len(cols)) == ("3m to Sep-25", "3m to Sep-26", 13)
    assert report.trend_header_label() == "Periods ending: September 2026"


def test_trend_layout_matches_sent_workbook(df, config):
    if not SEP_FILE.exists():
        pytest.skip("inputs/ is gitignored")
    import openpyxl
    ws = openpyxl.load_workbook(SEP_FILE)["Trend"]
    frame_ = calc.compute_report(df, config, 202609).trend_frame()
    assert list(frame_.columns) == [c.value for c in ws["B4:N4"][0]]
    assert list(frame_.index) == [r[0].value for r in ws["A5:A10"]]


def test_trend_pools_respondents_not_monthly_scores(config):
    # Month 1: 10 people, all promoters (NPS 100). Months 2-3: 30 people each,
    # half promoters, half detractors (NPS 0). Mean of monthly NPS = 33.3;
    # pooled over 70 people = (40 - 30) / 70 = 14.3.
    rows = (
        [frame([(1, 10, 4, 1.0)] * 10, month=202608)]
        + [frame([(1, 10, 4, 1.0)] * 15 + [(1, 0, 4, 1.0)] * 15, month=m)
           for m in (202609, 202610)]
    )
    trend = calc.compute_trend(pd.concat(rows), config, 202610)
    last = trend["Corvale Bank"][-1]
    assert last.result.base == 70
    assert last.display() == 14.3


def test_trend_blank_when_period_not_in_file(df, config):
    # File starts Jul-25, so the Aug-25 period (Jun-Aug) can't be complete.
    trend = calc.compute_report(df, config, 202608).trend_frame()
    assert trend.loc["Corvale Bank", "3m to Aug-25"] is None
    assert trend.loc["Corvale Bank", "3m to Sep-25"] is not None


def test_trend_suppresses_on_pooled_base(config):
    rows = [frame([(1, 10, 4, 1.0)] * 10, month=m) for m in (202608, 202609, 202610)]
    last = calc.compute_trend(pd.concat(rows), config, 202610)["Corvale Bank"][-1]
    assert last.result.base == 30 and last.display() == 100.0
    rows = [frame([(1, 10, 4, 1.0)] * n, month=m)
            for m, n in ((202608, 10), (202609, 10), (202610, 9))]
    last = calc.compute_trend(pd.concat(rows), config, 202610)["Corvale Bank"][-1]
    assert last.display() == "*"
