"""Every figure in the report is calculated here, and only here.

The workbook writer and the Streamlit app both read the results of this
module; neither computes a percentage. Definitions follow
inputs/report_spec.md:

- percentages are weighted by `weight`, bases are unweighted counts;
- don't know (99) is left out of the base and of every figure;
- a base under 30 shows '*' in place of every figure except the base;
- rounding to 1 dp happens once, on the printed value (assumptions #8).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

from data import BankConfig, Month, month_long, shift_month

SUPPRESS_BELOW = 30
SUPPRESSED = "*"
TOTAL_LABEL = "Total market"

DONT_KNOW = 99
NPS_SCORES = range(0, 11)  # valid nps_rec answers; 99 is excluded
SAT_SCORES = range(1, 6)  # valid sat_overall answers; 99 is excluded

# Column headers B4:H4 of the Summary sheet, in order.
SUMMARY_COLUMNS = (
    "Base (n)", "Promoters %", "Passives %", "Detractors %", "NPS",
    "Change vs previous month", "Satisfied %",
)


@dataclass(frozen=True)
class NpsResult:
    """Unrounded, weighted. Percentages are NaN when the base is 0."""
    base: int
    promoters: float
    passives: float
    detractors: float

    @property
    def nps(self) -> float:
        return self.promoters - self.detractors


@dataclass(frozen=True)
class SatResult:
    base: int
    satisfied: float


@dataclass(frozen=True)
class SummaryRow:
    label: str
    nps: NpsResult
    sat: SatResult
    prev: NpsResult | None  # None when the previous month is not in the file

    def change(self) -> float | None:
        """Unrounded change in NPS; None when there is no previous month."""
        if self.prev is None:
            return None
        return self.nps.nps - self.prev.nps

    def display(self) -> dict[str, int | float | str | None]:
        """The printed values, keyed by Summary column header."""
        n = self.nps.base
        if self.prev is None:
            change = None  # blank: nothing to compare with
        elif min(n, self.prev.base) < SUPPRESS_BELOW:
            change = SUPPRESSED
        else:
            change = round1(self.change())
        return dict(zip(SUMMARY_COLUMNS, (
            n,
            show(self.nps.promoters, n),
            show(self.nps.passives, n),
            show(self.nps.detractors, n),
            show(self.nps.nps, n),
            change,
            show(self.sat.satisfied, self.sat.base),  # own base (assumptions #2)
        )))


def row_masks(df: pd.DataFrame, config: BankConfig) -> dict[str, pd.Series]:
    """Who is in each report row: five brands, then Total market.

    Total market is everyone in df, whatever their main_bank code, so a code
    missing from the config still counts there (assumptions #9).
    """
    masks = {b.name: df["main_bank"].isin(b.codes) for b in config.brands}
    masks[TOTAL_LABEL] = pd.Series(True, index=df.index)
    return masks


def _share(weight: pd.Series, hit: pd.Series) -> float:
    total = weight.sum()
    return float(100 * weight[hit].sum() / total) if total > 0 else math.nan


def nps(df: pd.DataFrame) -> NpsResult:
    """NPS over the respondents in df, leaving out don't know."""
    scored = df[df["nps_rec"].isin(NPS_SCORES)]
    score, w = scored["nps_rec"], scored["weight"]
    return NpsResult(
        base=len(scored),
        promoters=_share(w, score >= 9),
        passives=_share(w, score.isin([7, 8])),
        detractors=_share(w, score <= 6),
    )


def satisfied(df: pd.DataFrame) -> SatResult:
    """Satisfied % (4 or 5) among those answering 1-5; don't know left out."""
    answered = df[df["sat_overall"].isin(SAT_SCORES)]
    return SatResult(
        base=len(answered),
        satisfied=_share(answered["weight"], answered["sat_overall"] >= 4),
    )


def round1(x: float) -> float:
    """Round to 1 dp, half away from zero, as Excel does.

    Python's round() rounds half to even (round(0.25, 1) == 0.2), which an
    analyst checking in Excel would not expect.
    """
    return float(Decimal(repr(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def show(value: float | None, base: int) -> float | str | None:
    """The printed form of one figure: '*' under the suppression base."""
    if base < SUPPRESS_BELOW:
        return SUPPRESSED
    if value is None:
        return None
    return round1(value)


def compute_summary(
    df: pd.DataFrame, config: BankConfig, month: Month
) -> tuple[SummaryRow, ...]:
    """The six Summary rows for `month`, in report order."""
    prev_month = shift_month(month, -1)
    has_prev = bool((df["wave_month"] == prev_month).any())
    this = df[df["wave_month"] == month]
    last = df[df["wave_month"] == prev_month]
    this_masks, last_masks = row_masks(this, config), row_masks(last, config)
    return tuple(
        SummaryRow(
            label=label,
            nps=nps(this[mask]),
            sat=satisfied(this[mask]),
            prev=nps(last[last_masks[label]]) if has_prev else None,
        )
        for label, mask in this_masks.items()
    )


@dataclass(frozen=True)
class Report:
    """Everything the workbook and the app show, already rounded and starred.

    This is the one boundary between calculation and output: consumers read
    these values and place them, nothing more.
    """
    data_month: Month
    summary: tuple[SummaryRow, ...]

    def header_label(self) -> str:
        """Summary A2. The data month, never the build date."""
        return f"Data month: {month_long(self.data_month)}"

    def summary_frame(self) -> pd.DataFrame:
        """Summary B5:H10: index = row labels (A5:A10), columns = B4:H4.

        dtype object keeps each cell as printed: an int base stays an int
        and '*' sits beside numbers without coercing the column.
        """
        return pd.DataFrame(
            [list(r.display().values()) for r in self.summary],
            index=pd.Index([r.label for r in self.summary], name="Brand"),
            columns=list(SUMMARY_COLUMNS),
            dtype=object,
        )


def compute_report(df: pd.DataFrame, config: BankConfig, month: Month) -> Report:
    """The whole report for `month`. Trend is added in a later step."""
    return Report(data_month=month, summary=compute_summary(df, config, month))
