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

from calculations import DONT_KNOW, SUPPRESS_BELOW, row_masks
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


# --- C05 ---------------------------------------------------------------------

def _code_text(code) -> str:
    return "blank" if pd.isna(code) else str(int(code))


def check_unmapped_bank_codes(
    df: pd.DataFrame, meta, config: BankConfig, month: Month
) -> CheckResult:
    """Every main_bank code is one bank_codes.yml knows about.

    Not fixed automatically: whether a new code continues an existing row
    (a rebrand) or is a new bank is the account team's decision, recorded in
    config/bank_codes.yml (assumptions #4).
    """
    labels = getattr(meta, "variable_value_labels", {}).get("main_bank", {})
    known = config.known_codes()
    unmapped = df[~df["main_bank"].isin(known)]
    if unmapped.empty:
        return CheckResult("C05", "unmapped_bank_codes", Severity.PASS,
                           "Every main bank code in the file is in bank_codes.yml.")

    window = report_window(month)
    counts = df.groupby(["main_bank", "wave_month"], dropna=False).size()
    mapped = {c: b.name for b in config.brands for c in b.codes}
    lines = []
    for code, rows in unmapped.groupby(unmapped["main_bank"], dropna=False):
        label = labels.get(code, "no label")
        per_month = rows["wave_month"].value_counts().sort_index()
        where = ", ".join(f"{n} people in {month_long(int(m))}" for m, n in per_month.items())
        line = (
            f"Q1 (main bank) has code {_code_text(code)}, labelled '{label}' in the file, "
            f"for {where}. It isn't in our brand list, so these people fall out of every "
            "brand row (they're still in Total market)."
        )
        # A listed code that empties the month the new one appears: a rename.
        first = int(per_month.index.min())
        before = shift_month(first, -1)
        for old, name in mapped.items():
            n_before = int(counts.get((old, before), 0))
            if n_before and not counts.get((old, first), 0):
                line += (
                    f" In the same month code {old} ({name}) fell from {n_before} to 0, "
                    "which looks like a renamed brand."
                )
        lines.append(line)

    in_window = unmapped["wave_month"].isin(window).any()
    return CheckResult(
        "C05", "unmapped_bank_codes", Severity.FAIL if in_window else Severity.WARN,
        " ".join(lines),
        "Ask the account team whether the new code continues an existing row or is a "
        "new bank. Record the decision in config/bank_codes.yml (add the code to that "
        "brand's codes, with a provisional: note until confirmed) and rebuild. Don't "
        "edit the data file.",
    )


# --- C06 ---------------------------------------------------------------------

LABEL_CHECKED = ("main_bank", "nps_rec", "sat_overall")


def check_label_drift(meta, dictionary: Dictionary) -> list[CheckResult]:
    """Question wording and code labels match the data dictionary.

    A WARN, not a FAIL: a changed label doesn't change a figure by itself,
    but it is where an unannounced change shows up first.
    """
    file_labels = getattr(meta, "variable_value_labels", {})
    file_wording = getattr(meta, "column_names_to_labels", {})
    problems = []
    for var in LABEL_CHECKED:
        expected_wording = dictionary.variable_labels.get(var)
        if file_wording.get(var) != expected_wording:
            problems.append(
                f"The wording of {var} has changed: '{file_wording.get(var)}' in the file, "
                f"'{expected_wording}' in our data dictionary."
            )
        expected = dictionary.codes.get(var, {})
        for code, label in sorted(file_labels.get(var, {}).items()):
            code = int(code)
            if code not in expected:
                problems.append(
                    f"Code {code} of {var} is labelled '{label}' in the file but isn't "
                    "in our data dictionary."
                )
            elif expected[code] and expected[code] != label:
                problems.append(
                    f"Code {code} of {var} is labelled '{label}' in the file but "
                    f"'{expected[code]}' in our data dictionary."
                )
    if not problems:
        return [CheckResult("C06", "label_drift", Severity.PASS,
                            "Question wording and code labels match the data dictionary.")]
    return [
        CheckResult("C06", "label_drift", Severity.WARN, p,
                    "Confirm the change with Fieldline. Update the data dictionary if it "
                    "is intended.")
        for p in problems
    ]


# --- C07-C12: values, weights and dates ------------------------------------------

# Judgement, not given (assumptions #14).
WEIGHT_SUM_TOLERANCE = 0.01  # a month's weights sum to its row count within 1%
WEIGHT_MEDIAN_TOLERANCE = 0.02  # and to within 2% of the median month
WEIGHT_MIN, WEIGHT_MAX = 0.2, 5.0

SCORE_VARS = ("nps_rec", "sat_overall")  # feed the report: bad codes FAIL
OTHER_CODED_VARS = ("region", "age_band", "gender",
                    "prod_1", "prod_2", "prod_3", "prod_4", "prod_5")  # not used: WARN


def _scoped(bad: pd.DataFrame, month: Month) -> Severity:
    """FAIL if any bad row is in the report window, else WARN (assumptions #12)."""
    return Severity.FAIL if bad["wave_month"].isin(report_window(month)).any() else Severity.WARN


def _values_text(values: pd.Series) -> str:
    return ", ".join(_code_text(v) for v in sorted(values.unique(), key=lambda v: (pd.isna(v), v)))


def _bad_codes(df: pd.DataFrame, var: str, dictionary: Dictionary) -> pd.DataFrame:
    allowed = set(dictionary.codes.get(var, {}))
    return df[~df[var].isin(allowed)]  # blanks are not in allowed either


def check_score_ranges(df: pd.DataFrame, dictionary: Dictionary, month: Month) -> CheckResult:
    """Q2 and Q3 hold only dictionary codes (0-10 / 1-5, or 99), never blank."""
    problems, worst = [], Severity.PASS
    for var in SCORE_VARS:
        bad = _bad_codes(df, var, dictionary)
        if bad.empty:
            continue
        problems.append(
            f"{var} has {len(bad)} answers outside the allowed codes "
            f"({_values_text(bad[var])}) in {_months_text(bad['wave_month'])}."
        )
        if _scoped(bad, month) is Severity.FAIL:
            worst = Severity.FAIL
        elif worst is Severity.PASS:
            worst = Severity.WARN
    if not problems:
        return CheckResult("C07", "score_ranges", Severity.PASS,
                           "Q2 and Q3 hold only allowed codes, with no blanks.")
    return CheckResult(
        "C07", "score_ranges", worst,
        " ".join(problems) + " A blank is not a don't know (99), so it can't be left out quietly.",
        "Ask Fieldline what these answers should be. Don't recode by hand.",
    )


def check_other_codes(df: pd.DataFrame, dictionary: Dictionary) -> CheckResult:
    """Variables the report doesn't use still hold dictionary codes."""
    problems = []
    for var in OTHER_CODED_VARS:
        if var not in df.columns:
            continue
        bad = _bad_codes(df, var, dictionary)
        if not bad.empty:
            problems.append(f"{var} has unexpected codes {_values_text(bad[var])} "
                            f"({len(bad)} interviews)")
    if not problems:
        return CheckResult("C08", "other_codes", Severity.PASS,
                           "Region, age, gender and product codes match the data dictionary.")
    return CheckResult(
        "C08", "other_codes", Severity.WARN,
        "; ".join(problems) + ". These aren't used in the report.",
        "Pass on to Fieldline.",
    )


def check_weights_valid(df: pd.DataFrame, month: Month) -> CheckResult:
    """Every weight is present and above zero."""
    bad = df[~(df["weight"] > 0)]  # NaN compares False, so blanks are caught
    if bad.empty:
        return CheckResult("C09", "weights_valid", Severity.PASS,
                           "Every interview has a positive weight.")
    return CheckResult(
        "C09", "weights_valid", _scoped(bad, month),
        f"{len(bad)} interviews in {_months_text(bad['wave_month'])} have a missing, "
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
        f"{len(bad)} interviews in {_months_text(bad['wave_month'])} have weights outside "
        f"{WEIGHT_MIN}-{WEIGHT_MAX:g} (smallest {bad['weight'].min():.2f}, largest "
        f"{bad['weight'].max():.2f}). A few people are carrying a lot of the result.",
        "Ask Fieldline for their weighting caps.",
    )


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
        f"{len(bad)} interviews counted towards {_months_text(bad['wave_month'])} have a "
        f"missing date or one outside that month ({shown}).",
        "Ask Fieldline whether the month assignment is right.",
    )


# --- C13-C15, C17: coverage and plausibility -------------------------------------

MONTH_SIZE_TOLERANCE = 0.05  # rows per month within 5% of the median month
DONT_KNOW_SHIFT = 10.0  # percentage points vs the previous three months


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
        f"There is no data for {_months_text(gaps)}. "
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
    results.append(check_unmapped_bank_codes(df, meta, config, month))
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
        check_dont_know_rate(df, month),
    ]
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
