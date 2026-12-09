"""C01-C02: the file has the right shape and the month asked for."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from data import Dictionary, Month, available_months, month_long

from .base import CheckResult, Severity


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
