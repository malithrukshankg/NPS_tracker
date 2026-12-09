"""C05-C08, C20: codes and labels match the config and the data dictionary."""
from __future__ import annotations

import pandas as pd

from data import BankConfig, Dictionary, Month, month_long, shift_month

from .base import (CheckResult, Severity, code_text, months_text, report_window,
                   scoped_severity, values_text)

SCORE_VARS = ("nps_rec", "sat_overall")  # feed the report: bad codes FAIL
OTHER_CODED_VARS = ("region", "age_band", "gender",
                    "prod_1", "prod_2", "prod_3", "prod_4", "prod_5")  # not used: WARN


def _bad_codes(df: pd.DataFrame, var: str, dictionary: Dictionary) -> pd.DataFrame:
    allowed = set(dictionary.codes.get(var, {}))
    return df[~df[var].isin(allowed)]  # blanks are not in allowed either


def check_unmapped_bank_codes(
    df: pd.DataFrame, meta, config: BankConfig, month: Month
) -> CheckResult:
    """Every main_bank code is one bank_codes.yml knows about.

    Not fixed automatically: whether a new code continues an existing row
    (a rebrand) or is a new bank is the account team's decision, recorded in
    config/bank_codes.yml (assumptions #3).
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
            f"Q1 (main bank) has code {code_text(code)}, labelled '{label}' in the file, "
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


def check_score_ranges(df: pd.DataFrame, dictionary: Dictionary, month: Month) -> CheckResult:
    """Q2 and Q3 hold only dictionary codes (0-10 / 1-5, or 99), never blank."""
    problems, worst = [], Severity.PASS
    for var in SCORE_VARS:
        bad = _bad_codes(df, var, dictionary)
        if bad.empty:
            continue
        problems.append(
            f"{var} has {len(bad)} answers outside the allowed codes "
            f"({values_text(bad[var])}) in {months_text(bad['wave_month'])}."
        )
        if scoped_severity(bad, month) is Severity.FAIL:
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
            problems.append(f"{var} has unexpected codes {values_text(bad[var])} "
                            f"({len(bad)} interviews)")
    if not problems:
        return CheckResult("C08", "other_codes", Severity.PASS,
                           "Region, age, gender and product codes match the data dictionary.")
    return CheckResult(
        "C08", "other_codes", Severity.WARN,
        "; ".join(problems) + ". These aren't used in the report.",
        "Pass on to Fieldline.",
    )


def check_provisional_mapping(config: BankConfig) -> CheckResult:
    """No brand mapping in bank_codes.yml is still waiting for sign-off.

    A provisional mapping lets the report build while the account team
    decides, but every log and the app keep saying so until it's confirmed.
    """
    pending = [b for b in config.brands if b.provisional]
    if not pending:
        return CheckResult("C20", "provisional_mapping", Severity.PASS,
                           "Every brand mapping in bank_codes.yml is confirmed.")
    parts = [f"{b.name} includes codes {', '.join(str(c) for c in b.codes)} on a "
             f"provisional basis: {b.provisional}" for b in pending]
    return CheckResult(
        "C20", "provisional_mapping", Severity.WARN,
        " ".join(parts) + " Waiting for the account team to confirm.",
        "Get the decision confirmed, then delete the provisional: line in "
        "config/bank_codes.yml (and rename the row if asked) and rebuild.",
    )
