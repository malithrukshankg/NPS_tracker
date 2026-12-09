"""Shared pieces: result types, the report window, message helpers."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import pandas as pd

from data import Month, month_long, shift_month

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


def months_text(months) -> str:
    return ", ".join(month_long(int(m)) for m in sorted(set(months)))


def code_text(code) -> str:
    return "blank" if pd.isna(code) else str(int(code))


def scoped_severity(bad: pd.DataFrame, month: Month) -> Severity:
    """FAIL if any bad row is in the report window, else WARN (assumptions #12)."""
    return Severity.FAIL if bad["wave_month"].isin(report_window(month)).any() else Severity.WARN


def values_text(values: pd.Series) -> str:
    return ", ".join(code_text(v) for v in sorted(values.unique(), key=lambda v: (pd.isna(v), v)))
