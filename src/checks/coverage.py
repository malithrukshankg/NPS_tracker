"""C12-C15, C17: dates, months and bank counts look like a normal month."""
from __future__ import annotations

import pandas as pd

from calculations import DONT_KNOW, SUPPRESS_BELOW, row_masks
from data import BankConfig, Month, available_months, month_long, shift_month

from .base import CheckResult, Severity, months_text, report_window

MONTH_SIZE_TOLERANCE = 0.05  # rows per month within 5% of the median month
DONT_KNOW_SHIFT = 10.0  # percentage points vs the previous three months


def check_interview_dates(df: pd.DataFrame) -> CheckResult:
    """Each interview was done in the calendar month it counts towards."""
    dates = pd.to_datetime(df["int_date"], errors="coerce")
    date_month = dates.dt.year * 100 + dates.dt.month
    bad = df[dates.isna() | (date_month != df["wave_month"])]
    if bad.empty:
        return CheckResult("C12", "interview_dates", Severity.PASS,
                           "Every interview date falls in the month it counts towards.")
    bad_dates = dates[bad.index]
    shown = (f"{bad_dates.min():%d %b %Y} to {bad_dates.max():%d %b %Y}"
             if bad_dates.notna().any() else "no date given")
    return CheckResult(
        "C12", "interview_dates", Severity.WARN,
        f"{len(bad)} interviews counted towards {months_text(bad['wave_month'])} have a "
        f"missing date or one outside that month ({shown}).",
        "Ask Fieldline whether the month assignment is right.",
    )


def check_month_coverage(df: pd.DataFrame, month: Month) -> CheckResult:
    """No month is missing between the file's first month and the report month."""
    present = set(available_months(df))
    first = min(present)
    expected, m = [], first
    while m <= month:
        expected.append(m)
        m = shift_month(m, 1)
    gaps = [m for m in expected if m not in present]
    if not gaps:
        return CheckResult("C13", "month_coverage", Severity.PASS,
                           f"No months missing from {month_long(first)} to {month_long(month)}.")
    in_window = set(gaps) & set(report_window(month))
    return CheckResult(
        "C13", "month_coverage", Severity.FAIL if in_window else Severity.WARN,
        f"There is no data for {months_text(gaps)}. "
        + ("Change vs previous month or some trend periods can't be calculated."
           if in_window else "Those months are older than this report uses."),
        "Ask Fieldline whether the month was dropped from this delivery.",
    )


def check_month_sizes(df: pd.DataFrame) -> CheckResult:
    """Each month has about as many interviews as the others."""
    sizes = df.groupby("wave_month").size()
    median = sizes.median()
    odd = sizes[(sizes - median).abs() > MONTH_SIZE_TOLERANCE * median]
    if odd.empty:
        return CheckResult("C14", "month_sizes", Severity.PASS,
                           f"Every month has about {median:.0f} interviews.")
    parts = [f"{month_long(int(m))} has {n}" for m, n in odd.items()]
    return CheckResult(
        "C14", "month_sizes", Severity.WARN,
        f"{'; '.join(parts)} interviews. Other months have about {median:.0f}.",
        "Check the fieldwork notes, and ask Fieldline if they don't explain it.",
    )


def check_brand_presence(df: pd.DataFrame, config: BankConfig, month: Month) -> CheckResult:
    """A bank's customers don't vanish in a month: if they do, a code changed."""
    prev = shift_month(month, -1)
    this, last = df[df["wave_month"] == month], df[df["wave_month"] == prev]
    if last.empty:
        return CheckResult("C15", "brand_presence", Severity.PASS,
                           f"No {month_long(prev)} data to compare with.")
    now, before = row_masks(this, config), row_masks(last, config)
    vanished, halved = [], []
    for b in config.brands:
        n_now, n_before = int(now[b.name].sum()), int(before[b.name].sum())
        if n_before < SUPPRESS_BELOW:
            continue
        if n_now == 0:
            vanished.append(f"{b.name} had {n_before} respondents in {month_long(prev)} "
                            f"and 0 in {month_long(month)}")
        elif n_now < n_before / 2:
            halved.append(f"{b.name} fell from {n_before} respondents in {month_long(prev)} "
                          f"to {n_now} in {month_long(month)}")
    if not vanished and not halved:
        return CheckResult("C15", "brand_presence", Severity.PASS,
                           f"Every bank's respondent count is in line with {month_long(prev)}.")
    message = "; ".join(vanished + halved) + ". "
    message += ("A bank doesn't lose all its customers in a month. Usually the code changed "
                "in the file." if vanished else
                "That is a large drop for one month; the code may have changed.")
    return CheckResult(
        "C15", "brand_presence", Severity.FAIL if vanished else Severity.WARN, message,
        "See C05 and C06 and the fieldwork notes. Ask the account team before rebuilding.",
    )


def check_dont_know_rate(df: pd.DataFrame, month: Month) -> CheckResult:
    """Q2 don't know is in line with the previous three months (unweighted)."""
    def share(frame: pd.DataFrame) -> float:
        return 100 * float((frame["nps_rec"] == DONT_KNOW).mean())

    this = df[df["wave_month"] == month]
    previous = df[df["wave_month"].isin([shift_month(month, -k) for k in (1, 2, 3)])]
    if previous.empty or this.empty:
        return CheckResult("C17", "dont_know_rate", Severity.PASS,
                           "Not enough earlier months to compare the don't-know rate with.")
    now, before = share(this), share(previous)
    if abs(now - before) <= DONT_KNOW_SHIFT:
        return CheckResult("C17", "dont_know_rate", Severity.PASS,
                           f"'Don't know' at Q2 is {now:.1f}% in {month_long(month)}, against "
                           f"{before:.1f}% over the previous three months.")
    return CheckResult(
        "C17", "dont_know_rate", Severity.WARN,
        f"'Don't know' at Q2 is {now:.1f}% in {month_long(month)}, against {before:.1f}% "
        "over the previous three months. Those people are left out of every NPS figure.",
        "Ask Fieldline whether the question routing or wording changed.",
    )
