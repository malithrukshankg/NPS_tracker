"""C03-C04: each respondent counts once."""
from __future__ import annotations

import pandas as pd

from data import BankConfig, Month

from .base import CheckResult, Severity, months_text, report_window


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
        f"({months_text(removed['wave_month'])}, interview dates "
        f"{dates.min():%d %b %Y} to {dates.max():%d %b %Y}). The second copy of each "
        f"was removed before any figure was calculated. By main bank: {', '.join(by_brand)}."
    )
    return df[~dupes], CheckResult(
        "C03", "exact_duplicates", Severity.FIXED, message,
        "Nothing needed to build. Tell Fieldline, and mention it in the technical note.",
    )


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
        f"({months_text(repeated['wave_month'])}; e.g. {sample}). "
        "We can't tell which version is right.",
        "Send the IDs to Fieldline and rebuild from the corrected file.",
    )
