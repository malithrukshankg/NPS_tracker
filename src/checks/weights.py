"""C09-C11: weights are present, add up, and aren't extreme."""
from __future__ import annotations

import pandas as pd

from data import Month, month_long

from .base import CheckResult, Severity, months_text, scoped_severity

# Judgement, not given (assumptions #14).
WEIGHT_SUM_TOLERANCE = 0.01  # a month's weights sum to its row count within 1%
WEIGHT_MEDIAN_TOLERANCE = 0.02  # and to within 2% of the median month
WEIGHT_MIN, WEIGHT_MAX = 0.2, 5.0


def check_weights_valid(df: pd.DataFrame, month: Month) -> CheckResult:
    """Every weight is present and above zero."""
    bad = df[~(df["weight"] > 0)]  # NaN compares False, so blanks are caught
    if bad.empty:
        return CheckResult("C09", "weights_valid", Severity.PASS,
                           "Every interview has a positive weight.")
    return CheckResult(
        "C09", "weights_valid", scoped_severity(bad, month),
        f"{len(bad)} interviews in {months_text(bad['wave_month'])} have a missing, "
        "zero or negative weight, so every percentage for those months would be wrong.",
        "Ask Fieldline to re-run the weighting and re-deliver.",
    )


def check_weight_totals(df: pd.DataFrame) -> CheckResult:
    """Each month's weights add up to its interview count, like other months."""
    by_month = df.groupby("wave_month")["weight"].agg(["sum", "size"])
    median = by_month["sum"].median()
    off = by_month[
        ((by_month["sum"] - by_month["size"]).abs() > WEIGHT_SUM_TOLERANCE * by_month["size"])
        | ((by_month["sum"] - median).abs() > WEIGHT_MEDIAN_TOLERANCE * median)
    ]
    if off.empty:
        return CheckResult("C10", "weight_totals", Severity.PASS,
                           f"Each month's weights add up to its interview count (about {median:.0f}).")
    parts = [f"{month_long(int(m))} add up to {r['sum']:.1f} across {int(r['size'])} interviews"
             for m, r in off.iterrows()]
    return CheckResult(
        "C10", "weight_totals", Severity.WARN,
        f"Weights for {'; '.join(parts)}. Other months add up to about {median:.0f}.",
        "Ask Fieldline whether the weighting targets or the sample changed.",
    )


def check_extreme_weights(df: pd.DataFrame) -> CheckResult:
    """No single interview carries an outsized share of a result."""
    bad = df[(df["weight"] < WEIGHT_MIN) | (df["weight"] > WEIGHT_MAX)]
    if bad.empty:
        return CheckResult("C11", "extreme_weights", Severity.PASS,
                           f"All weights are between {WEIGHT_MIN} and {WEIGHT_MAX:g}.")
    return CheckResult(
        "C11", "extreme_weights", Severity.WARN,
        f"{len(bad)} interviews in {months_text(bad['wave_month'])} have weights outside "
        f"{WEIGHT_MIN}-{WEIGHT_MAX:g} (smallest {bad['weight'].min():.2f}, largest "
        f"{bad['weight'].max():.2f}). A few people are carrying a lot of the result.",
        "Ask Fieldline for their weighting caps.",
    )
