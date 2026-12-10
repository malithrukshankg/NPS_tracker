# The checks

Twenty checks run before any figure is calculated. Each one says what it looks
for, why it matters, and what to do next. The wording lives in
`src/checks/descriptions.py`, so the log and the app show the same text.

## How a result is graded

| Result | Meaning |
|---|---|
| **PASS** | Nothing found. |
| **FIXED** | A problem was found and safely corrected. Always reported, never silent. |
| **WARN** | Worth a look, but the report is still produced. |
| **FAIL** | No workbook is written and the command exits 1. |

Most checks are **scoped**. A problem inside the months the report reads — the
selected month and the 14 before it, which the 13 trend periods need — fails
the build. The same problem only in older months warns, so an earlier month
can still be rebuilt while a current question is open.

---

## Is the file the one we expect?

### C01 required_variables
Every variable in the data dictionary is present and numeric. The report
cannot be built without them, and a renamed column would otherwise fail
quietly. *Whole file.*

### C02 report_month_present
The selected month has interviews in the file. Stops a report being built for
a month the delivery does not cover. *Selected month.*

### C06 label_drift
Value and question labels for main bank, Q2 and satisfaction match the data
dictionary. A new or reworded label is where an unannounced code change first
shows — including a brand renamed in place, which changes no figure but leaves
a stale row heading. *Whole file. WARN.*

### C08 other_codes
Region, age, gender and product codes are in the data dictionary. Not used in
the report, so only a warning, but a sign the file has changed. *Whole file.
WARN.*

---

## Is each respondent counted once?

### C03 exact_duplicates
No two rows are identical in every column. A re-sent upload doubles some
interviews and inflates every figure. The second copy is removed before
anything is calculated and the removal is always reported. *Whole file.
FIXED.*

In October this removed 40 interviews, all dated 14–15 October, matching the
upload Fieldline re-sent on the 16th.

### C04 conflicting_ids
Each respondent ID appears once, after exact duplicates are removed. Two
different sets of answers under one ID cannot be resolved by code — there is
no way to tell which is right — so this stops the build rather than guessing.
*Report months.*

---

## Are the values what we think they are?

### C05 unmapped_bank_codes
Every main bank code in the file is listed in `config/bank_codes.yml`, as a
brand or as Other. An unknown code drops its respondents out of every brand
row. This is how the Kestrel rebrand (code 14) was caught. *Report months.*

### C07 score_ranges
Q2 answers are 0–10 or don't-know; satisfaction is 1–5 or don't-know. An
out-of-range answer would be counted in the wrong group. *Report months.*

---

## Do the weights behave?

### C09 weights_valid
Every interview has a weight above zero. Percentages are weighted, so a
missing or zero weight silently drops that interview from them. *Report
months.*

### C10 weight_totals
Each month's weights add up to about its number of interviews, and to about
the same as other months. A month that adds up differently means the weighting
or the sample changed. October totalled 489.7 against 450, so this would have
caught the duplicates on its own. *Whole file.*

### C11 extreme_weights
All weights are between 0.2 and 5. A very large weight lets a few people carry
the result. *Whole file. WARN.*

---

## Is the month complete and plausible?

### C12 interview_dates
Each interview date falls inside the month it is counted towards. Interviews
in the wrong month would move figures between months. *Whole file. WARN.*

### C13 month_coverage
No month is missing between the start of the file and the selected month. A
gap breaks the change against last month and the 3-month trend. *Selected
month.*

### C14 month_sizes
Every month has about the same number of interviews. A month well above or
below the rest points to duplicates or missing data. *Whole file. WARN.*

### C15 brand_presence
No bank with a usable base last month has lost all, or more than half, of its
respondents this month. A bank does not lose its customers in a month; usually
the code changed in the file. Kestrel went from 51 to 0. *Selected month.*

### C16 trend_pool_complete
Each 3-month trend figure has respondents from all three months. A pool
missing a month still prints a normal-looking number — a wrong figure that
looks right, with no `*` to warn anyone. Without this check October's trend
would have shown Kestrel at −0.6 on a pooled base of 98, built from two months
only. *Report months.*

### C17 dont_know_rate
The share of don't-know at Q2 is within 10 points of the previous three
months. A jump suggests the question wording or routing changed. *Selected
month. WARN.*

---

## Does the finished report hold together?

### C18 arithmetic
The calculated report adds up: Promoters + Passives + Detractors = 100, NPS =
Promoters − Detractors, bases reconcile, and `*` appears exactly where the base
is under 30. This one guards the report code itself rather than the data.
*Selected month.*

---

## Has anything changed behind us?

### C19 history_moved
Months already reported match the previous delivery on record. If past data
changed, figures already sent to the client would now come out differently.
Each successful build saves a fingerprint of every month; the next delivery is
compared against it. Only `build_report.py` saves a delivery — the app does
not. *Whole file. WARN.*

### C20 provisional_mapping
No bank code mapping in `config/bank_codes.yml` is marked provisional. A
provisional mapping still needs the account team's confirmation, so the
warning repeats on every run until someone removes the note. *Whole file.
WARN.*
