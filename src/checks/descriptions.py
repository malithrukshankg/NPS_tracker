"""What each check looks for and why, in plain words, for the app and the
check log.

Kept beside the checks so a new check gets its description in the same
place. Scope says what the check reads:

    Whole file       every month in the delivery; same result whatever month
                     is selected
    Report months    the selected month and the 14 before it (assumptions #12):
                     a problem there FAILs, the same problem only in older
                     months WARNs
    Selected month   the selected month, compared with the months before it
"""
from __future__ import annotations

from dataclasses import dataclass

WHOLE_FILE = "Whole file"
REPORT_MONTHS = "Report months (selected month and the 14 before it)"
SELECTED_MONTH = "Selected month"


@dataclass(frozen=True)
class CheckDescription:
    looks_for: str
    why: str
    scope: str


DESCRIPTIONS: dict[str, CheckDescription] = {
    "C01": CheckDescription(
        "Every variable in the data dictionary is in the file and is numeric.",
        "The report can't be built without them, and a renamed column would "
        "otherwise fail quietly.",
        WHOLE_FILE),
    "C02": CheckDescription(
        "The selected month has interviews in the file.",
        "Stops a report being built for a month the delivery doesn't cover.",
        SELECTED_MONTH),
    "C03": CheckDescription(
        "No two rows are identical in every column.",
        "A re-sent upload doubles some interviews and inflates every figure. "
        "The second copy is removed before anything is calculated (FIXED), "
        "and it is always reported.",
        WHOLE_FILE),
    "C04": CheckDescription(
        "Each respondent ID appears once, after exact duplicates are removed.",
        "Two different sets of answers under one ID can't be resolved by code: "
        "we can't tell which is right.",
        REPORT_MONTHS),
    "C05": CheckDescription(
        "Every main bank code in the file is in config/bank_codes.yml, as a "
        "brand or as Other.",
        "An unknown code drops its respondents out of every brand row. This is "
        "how the Kestrel rebrand (code 14) is caught.",
        REPORT_MONTHS),
    "C06": CheckDescription(
        "Value and question labels for main bank, Q2 and satisfaction match "
        "the data dictionary.",
        "A new or reworded label is where an unannounced code change first shows.",
        WHOLE_FILE),
    "C07": CheckDescription(
        "Q2 answers are 0-10 or 99 (don't know); satisfaction is 1-5 or 99; "
        "no blanks.",
        "An out-of-range answer would be counted in the wrong group.",
        REPORT_MONTHS),
    "C08": CheckDescription(
        "Region, age, gender and product codes are in the data dictionary.",
        "Not used in the report, so only a warning, but a sign the file changed.",
        WHOLE_FILE),
    "C09": CheckDescription(
        "Every interview has a weight above zero.",
        "Percentages are weighted; a missing or zero weight silently drops the "
        "interview from them.",
        REPORT_MONTHS),
    "C10": CheckDescription(
        "Each month's weights add up to about its number of interviews, and "
        "about the same as other months.",
        "A month that adds up differently means the weighting or the sample "
        "changed (October was 489.7 against 450 before duplicates were removed).",
        WHOLE_FILE),
    "C11": CheckDescription(
        "All weights are between 0.2 and 5.",
        "A very large weight lets a few people carry the result.",
        WHOLE_FILE),
    "C12": CheckDescription(
        "Each interview date falls inside the month it is counted towards.",
        "Interviews in the wrong month would move figures between months.",
        WHOLE_FILE),
    "C13": CheckDescription(
        "No month is missing between the start of the file and the selected month.",
        "A gap breaks the change against last month and the 3-month trend.",
        SELECTED_MONTH),
    "C14": CheckDescription(
        "Every month has about the same number of interviews.",
        "A month well above or below the rest points to duplicates or "
        "missing data.",
        WHOLE_FILE),
    "C15": CheckDescription(
        "No bank with a usable base last month has lost all, or more than "
        "half, of its respondents this month.",
        "A bank doesn't lose its customers in a month; the code usually changed "
        "in the file (Kestrel: 51 to 0).",
        SELECTED_MONTH),
    "C16": CheckDescription(
        "Each 3-month trend figure has respondents from all three months.",
        "A pool missing a month still prints a normal-looking number: a wrong "
        "figure that looks right.",
        REPORT_MONTHS),
    "C17": CheckDescription(
        "The share of don't-know at Q2 is within 10 points of the previous "
        "three months.",
        "A jump suggests the question wording or routing changed.",
        SELECTED_MONTH),
    "C18": CheckDescription(
        "The calculated report adds up: P + Pa + D = 100, NPS = P - D, bases "
        "add up, * only where base is under 30.",
        "Guards the report code itself, not the data.",
        SELECTED_MONTH),
    "C19": CheckDescription(
        "Months already reported match the previous delivery on record.",
        "If past data changed, figures already sent would now come out "
        "differently. Only build_report.py saves a delivery; the app doesn't.",
        WHOLE_FILE),
    "C20": CheckDescription(
        "No bank code mapping in config/bank_codes.yml is marked provisional.",
        "A provisional mapping (Kestrel code 14) still needs the account "
        "team's confirmation.",
        WHOLE_FILE),
}


def describe(check_id: str) -> CheckDescription | None:
    return DESCRIPTIONS.get(check_id)
