# Corvale Brand NPS Tracker, October 2026: technical note

## 1. The September report sent to the client is wrong (Q2 only)

Some people answer "don't know" at Q2. The spec says to leave them out of the
base and out of every NPS figure. The hand-built report instead counted them
as detractors and kept them in the base.

That is not a guess. Calculating September that way reproduces the published
figures exactly: Corvale base 120, NPS 13.3. Done to spec, it is base 111 and
NPS **21.1**.

Rebuilding September and comparing it with the file that was sent
(`output/sep_2026_diff.txt`):

- **Summary:** 36 of 42 cells differ. Every Q2 column, in every row.
- **Satisfied %** matches in all six rows, so the data and the weights are
  fine. Only Q2 was handled wrongly.
- **Trend:** all 78 cells are too low, by between 2.7 and 12.8 points.
- **Direction:** Northgate was shown falling (−0.4) when it rose (+4.9), and
  Harbourline falling (−6.2) when it rose (+0.7).

## 2. The "13.3 to 4.8" drop is two separate problems at once

Running the old method on the October file as delivered gives Corvale 4.8, so
both figures Sam quoted are explained.

| Corvale | Old method | To spec |
|---|---|---|
| September | 13.3 | 21.1 |
| October | 4.8 (duplicates included) | 18.8 |
| Change | −8.5 | −2.3 |

A fall of 2.3 points is normal movement. Corvale's monthly NPS has moved by as
much as 11.5 points between months, on bases of 110 to 145. The smoother
3-month figure goes from 24.2 to 21.6.

## 3. Duplicate interviews (fixed automatically)

October has 490 rows. Every other month has exactly 450. The extra 40 are
exact copies — identical in every column — and all were interviewed on 14 or
15 October, which is the upload Fieldline re-sent on the 16th. The weights
confirm it: they add up to 489.7 instead of 450. Sixteen of the copies are
Corvale customers.

Exact copies are removed automatically and always reported (C03). A respondent
ID that repeats with *different* answers is not safe to resolve, so it stops
the build instead (C04).

## 4. Kestrel rebrand (not fixed by code)

Q1 has a new code, 14 "Kestrel Bank", which is not in the data dictionary.
Code 4 drops from 51 respondents in September to none in October, and code 14
holds 49 once duplicates are removed. Fieldline's notes say Kestrel Mutual
began trading as Kestrel Bank on 1 October.

Whether that is one continuous series is a client-facing decision, so the code
does not make it. Three checks stop the build: C05 (unknown code), C15 (a
brand's customers disappear) and C16 (a trend period missing one of its three
months).

C16 is the one that matters most. Without it the Trend sheet would print −0.6
for Kestrel on a base of 98 — above the suppression threshold, so no asterisk
— built from August and September only. A wrong number that looks right.
Evidence: `output/checks_202610_run1_before_kestrel_decision.txt`.

I recorded the decision I would recommend as provisional: code 14 joins the
Kestrel Mutual row. C20 warns on every run until someone confirms it. On that
basis Kestrel is base 44, NPS 7.8 in October.

## 5. What was built

- One command builds a month: `src/build_report.py --month YYYY-MM`. Any
  failed check exits 1 and writes no workbook.
- 20 checks run before any figure is calculated. Each says what is wrong and
  what to do about it.
- Every figure comes from one place (`pipeline.run_month`), used by both the
  workbook and the Streamlit app. The app shows failures instead of figures.
- Each successful build saves a fingerprint of every month, so the next
  delivery is warned if history has changed (C19).
- 123 tests, including September's spec-correct figures and a check that the
  app and the workbook agree.

## 6. Assumptions

`writing/assumptions.md` has the full list: 12 open questions, each with the
assumption used meanwhile. The ones that affect the figures:

- Rounding is half away from zero, applied to the printed figure only.
- October's change is measured against September recalculated (21.1), not the
  published 13.3.
- Trend cells suppress on the pooled base.
- The check thresholds are my judgement, not supplied by the spec.

## 7. What I would do next

- Reissue September, once the account team decides. Earlier reports can be
  checked the same way with `src/diff_workbook.py`.
- Get Sam's answer on Kestrel, then remove the provisional note.
- Ask Fieldline for the September `.sav`, so October's history can be checked
  rather than taken on trust.
- Set it up to run unattended (see README), and show the Satisfied % base.
