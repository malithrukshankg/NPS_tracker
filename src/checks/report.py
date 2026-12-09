"""C16, C18: checks on what the report would show.

C16 reads only the input data, so it runs with the data checks: it must be
able to stop a build before any figure exists. C18 checks the calculated
report itself, so it runs after compute_report (see check_report).
"""
from __future__ import annotations

import pandas as pd

from calculations import (SUPPRESS_BELOW, SUPPRESSED, TOTAL_LABEL, Report, nps,
                          period_months, round1, row_masks, trend_periods)
from data import BankConfig, Month, month_long, month_short

from .base import CheckResult, Severity

# How far printed figures may disagree because each is rounded on its own.
SUM_TOLERANCE = 0.2  # P + Pa + D vs 100
NPS_TOLERANCE = 0.1  # NPS vs P - D
CHANGE_TOLERANCE = 0.15  # Change vs NPS - previous NPS
# Printed values are binary floats: 15.7 - (43.4 - 27.8) is 0.10000000000000142.
FLOAT_SLACK = 1e-9


def check_trend_pool_complete(df: pd.DataFrame, config: BankConfig, month: Month) -> CheckResult:
    """A brand's 3-month figure pools all three months, never fewer.

    If a brand has respondents in some of a period's months but none in
    another, the trend cell still prints an ordinary-looking number built
    from less data, and the base stays above 30 so nothing is starred.
    This is how the Trend sheet would have hidden the Kestrel code change.
    """
    in_file = set(df["wave_month"].dropna().astype(int))
    partial = []
    for end in trend_periods(month):
        months = period_months(end)
        if not all(m in in_file for m in months):
            continue  # the cell is blank anyway
        pooled = df[df["wave_month"].isin(months)]
        masks = row_masks(pooled, config)
        for b in config.brands:
            have = set(pooled.loc[masks[b.name], "wave_month"].astype(int))
            missing = [m for m in months if m not in have]
            if have and missing:
                partial.append((b.name, end, len(have), missing))
    if not partial:
        return CheckResult("C16", "trend_pool_complete", Severity.PASS,
                           "Every brand's 3-month figures pool all three months.")
    parts = [
        f"{name} to {month_short(end)} pools only {n} of 3 months "
        f"({', '.join(month_long(m) for m in missing)} has none)"
        for name, end, n, missing in partial
    ]
    return CheckResult(
        "C16", "trend_pool_complete", Severity.FAIL,
        f"The 3-month figure for {'; '.join(parts)}. It would print a normal-looking "
        "number built from less data, with no * to warn anyone.",
        "Resolve the cause first (usually C05: a code not in bank_codes.yml). Never "
        "publish a partial 3-month figure.",
    )


def _off(actual: float, expected: float, tolerance: float) -> bool:
    return abs(actual - expected) > tolerance + FLOAT_SLACK


def _is_star(value) -> bool:
    return value == SUPPRESSED


def check_arithmetic(report: Report, df: pd.DataFrame, config: BankConfig) -> CheckResult:
    """The printed report agrees with itself and with the data.

    Guards the code, not the data: a FAIL here means a bug in the report code.
    """
    problems = []
    this = df[df["wave_month"] == report.data_month]
    rows_in_month = len(this)
    brand_codes = {c for b in config.brands for c in b.codes}
    other_base = nps(this[~this["main_bank"].isin(brand_codes)]).base

    bases = {}
    for row in report.summary:
        d = row.display()
        base = d["Base (n)"]
        bases[row.label] = base
        p, pa, dt, score = d["Promoters %"], d["Passives %"], d["Detractors %"], d["NPS"]

        if base > rows_in_month:
            problems.append(f"{row.label}: base {base} is more than the "
                            f"{rows_in_month} interviews in the month")
        figures = (p, pa, dt, score)
        if any(_is_star(v) for v in figures) != (base < SUPPRESS_BELOW):
            problems.append(f"{row.label}: '*' shown wrongly for base {base}")
        if not any(_is_star(v) for v in figures):
            if _off(p + pa + dt, 100, SUM_TOLERANCE):
                problems.append(f"{row.label}: Promoters + Passives + Detractors = "
                                f"{p + pa + dt:.1f}, not 100")
            if _off(score, p - dt, NPS_TOLERANCE):
                problems.append(f"{row.label}: NPS {score} is not Promoters {p} minus "
                                f"Detractors {dt}")
        sat = d["Satisfied %"]
        if _is_star(sat) != (row.sat.base < SUPPRESS_BELOW):
            problems.append(f"{row.label}: '*' shown wrongly for Satisfied % "
                            f"(base {row.sat.base})")
        change = d["Change vs previous month"]
        if row.prev is not None and not _is_star(change) and not _is_star(score):
            expected = score - round1(row.prev.nps)
            if _off(change, expected, CHANGE_TOLERANCE):
                problems.append(f"{row.label}: change {change} is not NPS {score} minus "
                                f"previous {round1(row.prev.nps)}")

    brand_total = sum(bases[b.name] for b in config.brands)
    if brand_total + other_base != bases[TOTAL_LABEL]:
        problems.append(f"brand bases ({brand_total}) plus other banks ({other_base}) "
                        f"don't add up to the Total market base ({bases[TOTAL_LABEL]})")

    for label, cells in report.trend.items():
        for cell in cells:
            if cell.result is None:
                continue
            if _is_star(cell.display()) != (cell.result.base < SUPPRESS_BELOW):
                problems.append(f"Trend {label} to {month_short(cell.end_month)}: '*' shown "
                                f"wrongly for pooled base {cell.result.base}")

    if not problems:
        return CheckResult("C18", "arithmetic", Severity.PASS,
                           "The printed figures add up, and '*' appears exactly where "
                           "the base is under 30.")
    return CheckResult(
        "C18", "arithmetic", Severity.FAIL,
        "Internal check failed: " + "; ".join(problems)
        + ". This is a fault in the report code, not in the data.",
        "Don't send the report. Raise it with whoever maintains the code.",
    )


def check_report(report: Report, df: pd.DataFrame, config: BankConfig) -> list[CheckResult]:
    """Checks that need the calculated report. Run after compute_report."""
    return [check_arithmetic(report, df, config)]
