"""Checks run every month, before any figure is calculated or shown.

Each check returns a CheckResult with a plain-words message (what is wrong)
and an action (what to do next). FAIL stops the build; WARN is shown and
logged; FIXED means the code corrected the data and says so.

Scope (assumptions #12): a problem inside the months the report uses (the
report month and the 14 before it, which the 13 trend periods need) is a
FAIL; the same problem only in older months is a WARN.

Where each check lives:

    base.py        Severity, CheckResult, report_window, message helpers
    structure.py   C01 required_variables, C02 report_month_present
    duplicates.py  C03 exact_duplicates (FIXED), C04 conflicting_ids
    codes.py       C05 unmapped_bank_codes, C06 label_drift,
                   C07 score_ranges, C08 other_codes, C20 provisional_mapping
    weights.py     C09 weights_valid, C10 weight_totals, C11 extreme_weights
    coverage.py    C12 interview_dates, C13 month_coverage, C14 month_sizes,
                   C15 brand_presence, C17 dont_know_rate
    report.py      C16 trend_pool_complete (runs with the data checks),
                   C18 arithmetic (runs on the calculated report: check_report)
    history.py     C19 history_moved, and the snapshots it compares
    runner.py      check_data (the order they run in), has_failures, format_log
    descriptions.py  what each check looks for, why, and its scope (for the app)

Callers use the names re-exported here: `import checks; checks.check_data(...)`.
"""
from .base import CheckResult, Severity, WINDOW_BACK, report_window
from .codes import (
    check_label_drift,
    check_other_codes,
    check_provisional_mapping,
    check_score_ranges,
    check_unmapped_bank_codes,
)
from .coverage import (
    check_brand_presence,
    check_dont_know_rate,
    check_interview_dates,
    check_month_coverage,
    check_month_sizes,
)
from .descriptions import CheckDescription, describe
from .duplicates import check_conflicting_ids, check_exact_duplicates
from .history import (check_history_moved, delivery_month, fingerprint_months, load_baseline,
                      write_snapshot)
from .report import check_arithmetic, check_report, check_trend_pool_complete
from .runner import check_data, format_log, has_failures
from .structure import check_report_month_present, check_required_variables
from .weights import check_extreme_weights, check_weight_totals, check_weights_valid

__all__ = [
    "CheckResult", "Severity", "WINDOW_BACK", "report_window",
    "check_data", "format_log", "has_failures", "CheckDescription", "describe",
    "check_required_variables", "check_report_month_present",
    "check_exact_duplicates", "check_conflicting_ids",
    "check_unmapped_bank_codes", "check_label_drift",
    "check_score_ranges", "check_other_codes", "check_provisional_mapping",
    "check_weights_valid", "check_weight_totals", "check_extreme_weights",
    "check_interview_dates", "check_month_coverage", "check_month_sizes",
    "check_brand_presence", "check_dont_know_rate",
    "check_trend_pool_complete", "check_arithmetic", "check_report",
    "check_history_moved", "delivery_month", "fingerprint_months", "load_baseline", "write_snapshot",
]
