"""Checks run every month, before any figure is calculated or shown.

Each check returns a CheckResult with a plain-words message (what is wrong)
and an action (what to do next). FAIL stops the build; WARN is shown and
logged; FIXED means the code corrected the data and says so.

Scope (assumptions #12): a problem inside the months the report uses (the
report month and the 14 before it, which the 13 trend periods need) is a
FAIL; the same problem only in older months is a WARN.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path

import pandas as pd

from data import BankConfig, Dictionary, Month, available_months, month_long, shift_month

# Months before the report month that the report reads: 13 trend periods of
# 3 months each reach back 14 months.
WINDOW_BACK = 14


class Severity(str, Enum):
    PASS = "PASS"
    FIXED = "FIXED"
    WARN = "WARN"
    FAIL = "FAIL"


@dataclass(frozen=True)
class CheckResult:
    check_id: str
    name: str
    severity: Severity
    message: str
    action: str = ""


def report_window(month: Month) -> list[Month]:
    """The months the report for `month` reads, oldest first."""
    return [shift_month(month, -k) for k in range(WINDOW_BACK, -1, -1)]


def _months_text(months) -> str:
    return ", ".join(month_long(int(m)) for m in sorted(set(months)))


# --- C01 ---------------------------------------------------------------------

def check_required_variables(df: pd.DataFrame, dictionary: Dictionary) -> CheckResult:
    """Every variable in the data dictionary is in the file (and numeric,
    apart from the interview date)."""
    missing = [v for v in dictionary.variable_labels if v not in df.columns]
    not_numeric = [
        v for v in dictionary.variable_labels
        if v in df.columns and v != "int_date"
        and not pd.api.types.is_numeric_dtype(df[v])
    ]
    if missing or not_numeric:
        parts = []
        if missing:
            parts.append(f"missing {', '.join(missing)}")
        if not_numeric:
            parts.append(f"text where numbers are expected in {', '.join(not_numeric)}")
        return CheckResult(
            "C01", "required_variables", Severity.FAIL,
            f"The data file has {'; '.join(parts)}. The report can't be built without them.",
            "Ask Fieldline to re-deliver the file. Don't rename or recode columns by hand.",
        )
    return CheckResult("C01", "required_variables", Severity.PASS,
                       f"All {len(dictionary.variable_labels)} expected variables are present.")


# --- C02 ---------------------------------------------------------------------

def check_report_month_present(df: pd.DataFrame, month: Month, data_file: Path) -> CheckResult:
    months = available_months(df)
    if month not in months:
        covers = (f"The file covers {month_long(months[0])} to {month_long(months[-1])}."
                  if months else "The file has no months at all.")
        return CheckResult(
            "C02", "report_month_present", Severity.FAIL,
            f"There are no interviews for {month_long(month)} in {Path(data_file).name}. {covers}",
            "Check the month you asked for, or that this is the right delivery.",
        )
    n = int((df["wave_month"] == month).sum())
    return CheckResult("C02", "report_month_present", Severity.PASS,
                       f"{n} interviews for {month_long(month)}.")


# --- C03 ---------------------------------------------------------------------

def check_exact_duplicates(
    df: pd.DataFrame, config: BankConfig
) -> tuple[pd.DataFrame, CheckResult]:
    """Drop rows that are identical in every column; keep the first copy.

    Safe to fix automatically: an identical copy carries no information, and
    keeping it counts one person twice. Runs over the whole file
    (assumptions #13).
    """
    dupes = df.duplicated(keep="first")
    if not dupes.any():
        return df, CheckResult("C03", "exact_duplicates", Severity.PASS,
                               "No interview appears twice.")
    removed = df[dupes]
    dates = pd.to_datetime(removed["int_date"])
    by_brand = [
        f"{b.name} {int(removed['main_bank'].isin(b.codes).sum())}"
        for b in config.brands if removed["main_bank"].isin(b.codes).any()
    ]
    other = int((~removed["main_bank"].isin(
        [c for b in config.brands for c in b.codes])).sum())
    if other:
        by_brand.append(f"other or unlisted codes {other}")
    message = (
        f"{len(removed)} interviews appeared twice as identical copies "
        f"({_months_text(removed['wave_month'])}, interview dates "
        f"{dates.min():%d %b %Y} to {dates.max():%d %b %Y}). The second copy of each "
        f"was removed before any figure was calculated. By main bank: {', '.join(by_brand)}."
    )
    return df[~dupes], CheckResult(
        "C03", "exact_duplicates", Severity.FIXED, message,
        "Nothing needed to build. Tell Fieldline, and mention it in the technical note.",
    )


# --- C04 ---------------------------------------------------------------------

def check_conflicting_ids(df: pd.DataFrame, month: Month) -> CheckResult:
    """After C03, every resp_id appears once. A repeat now has different
    answers, so we can't tell which copy is right."""
    repeated = df[df["resp_id"].duplicated(keep=False)]
    if repeated.empty:
        return CheckResult("C04", "conflicting_ids", Severity.PASS,
                           "Every respondent ID appears once.")
    ids = sorted(int(i) for i in repeated["resp_id"].unique())
    in_window = repeated["wave_month"].isin(report_window(month)).any()
    sample = ", ".join(str(i) for i in ids[:5]) + (" ..." if len(ids) > 5 else "")
    return CheckResult(
        "C04", "conflicting_ids", Severity.FAIL if in_window else Severity.WARN,
        f"{len(ids)} respondent IDs appear more than once with different answers "
        f"({_months_text(repeated['wave_month'])}; e.g. {sample}). "
        "We can't tell which version is right.",
        "Send the IDs to Fieldline and rebuild from the corrected file.",
    )


# --- Running the checks --------------------------------------------------------

def check_data(
    df: pd.DataFrame,
    meta,
    dictionary: Dictionary,
    config: BankConfig,
    month: Month,
    data_file: Path,
) -> tuple[pd.DataFrame, list[CheckResult]]:
    """Run the data checks in order. Returns the cleaned frame and the results.

    If a check leaves nothing sensible to check (no columns, no month), the
    later ones are not run.
    """
    results = [check_required_variables(df, dictionary)]
    if has_failures(results):
        return df, results
    results.append(check_report_month_present(df, month, data_file))
    if has_failures(results):
        return df, results
    df, dupes = check_exact_duplicates(df, config)
    results.append(dupes)
    results.append(check_conflicting_ids(df, month))
    return df, results


def has_failures(results: list[CheckResult]) -> bool:
    return any(r.severity is Severity.FAIL for r in results)


def format_log(
    results: list[CheckResult], *, month: Month, data_file: Path, run_at: datetime
) -> str:
    counts = {s: sum(r.severity is s for r in results) for s in Severity}
    outcome = (
        "BUILD STOPPED: fix the FAIL items below. No workbook was written."
        if counts[Severity.FAIL] else "OK TO BUILD."
    )
    lines = [
        f"Checks for {month_long(month)}",
        f"Data file: {Path(data_file).name}",
        f"Run at:    {run_at:%Y-%m-%d %H:%M}",
        "Summary:   " + ", ".join(f"{counts[s]} {s.value}" for s in Severity),
        f"Outcome:   {outcome}",
        "",
    ]
    for r in results:
        lines.append(f"[{r.severity.value}] {r.check_id} {r.name}")
        lines.append(f"    {r.message}")
        if r.action and r.severity is not Severity.PASS:
            lines.append(f"    What to do: {r.action}")
        lines.append("")
    return "\n".join(lines)
