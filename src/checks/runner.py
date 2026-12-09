"""Runs the data checks in order, and formats the check log."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

from data import BankConfig, Dictionary, Month, month_long

from .base import CheckResult, Severity
from .codes import (check_label_drift, check_other_codes, check_provisional_mapping,
                    check_score_ranges, check_unmapped_bank_codes)
from .coverage import (check_brand_presence, check_dont_know_rate, check_interview_dates,
                       check_month_coverage, check_month_sizes)
from .descriptions import describe
from .duplicates import check_conflicting_ids, check_exact_duplicates
from .history import check_history_moved
from .report import check_trend_pool_complete
from .structure import check_report_month_present, check_required_variables
from .weights import check_extreme_weights, check_weight_totals, check_weights_valid


def check_data(
    df: pd.DataFrame,
    meta,
    dictionary: Dictionary,
    config: BankConfig,
    month: Month,
    data_file: Path,
    history_dir: Path | None = None,
) -> tuple[pd.DataFrame, list[CheckResult]]:
    """Run the data checks in order. Returns the cleaned frame and the results.

    If a check leaves nothing sensible to check (no columns, no month), the
    later ones are not run. C19 runs only when a history folder is given.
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
    results.append(check_unmapped_bank_codes(df, meta, config, month))
    results.append(check_provisional_mapping(config))
    results.extend(check_label_drift(meta, dictionary))
    results += [
        check_score_ranges(df, dictionary, month),
        check_other_codes(df, dictionary),
        check_weights_valid(df, month),
        check_weight_totals(df),
        check_extreme_weights(df),
        check_interview_dates(df),
        check_month_coverage(df, month),
        check_month_sizes(df),
        check_brand_presence(df, config, month),
        check_trend_pool_complete(df, config, month),
        check_dont_know_rate(df, month),
    ]
    if history_dir is not None:
        results.append(check_history_moved(df, history_dir))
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
        about = describe(r.check_id)
        if about is not None:
            lines.append(f"    Checks:     {about.looks_for}")
            lines.append(f"    Why:        {about.why}")
            lines.append(f"    Scope:      {about.scope}")
        lines.append(f"    Result:     {r.message}")
        if r.action and r.severity is not Severity.PASS:
            lines.append(f"    What to do: {r.action}")
        lines.append("")
    return "\n".join(lines)
