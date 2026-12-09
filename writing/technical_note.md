# Corvale Brand NPS Tracker, October 2026: technical note

## 1. The September report sent to the client is wrong (Q2 only)

The hand build counted Q2 "don't know" (99) as a **detractor** and kept those
people in the base. The spec leaves them out of both. Run that way, the
`.sav` gives the published figures exactly: Corvale Sep base 120, NPS 13.3.
To spec it is base 111, NPS **21.1**.

Rebuilding September and diffing it with the sent file
(`output/sep_2026_diff.txt`):

- **Summary:** 36 of 42 cells differ, every Q2 column in every row.
  Satisfied % matches in all six, so the file and weights are fine.
- **Trend:** all 78 cells are understated, by 2.7 to 12.8 points.
- **Direction:** Northgate (−0.4 → +4.9) and Harbourline (−6.2 → +0.7) were
  reported as falling when they rose.

## 2. Sam's "13.3 → 4.8" is two defects stacked

The old method on the raw October file gives Corvale exactly **4.8**:

| Corvale | Old method | To spec |
|---|---|---|
| Sep | 13.3 | 21.1 |
| Oct | 4.8 (duplicates in) | 18.8 |
| Change | −8.5 | **−2.3** |

The −2.3 is noise: Corvale's monthly NPS has moved by up to 11.5 points on
bases of 110–145. The 3-month figure goes from 24.2 to 21.6.

## 3. Duplicate interviews (fixed automatically)

October has 490 rows against 450 in every other month. 40 are exact
copies, all interviewed 14–15 Oct, the upload Fieldline re-sent on 16 Oct.
Weights add to 489.7, not 450. 16 copies are Corvale customers. Copies are
dropped and reported (C03). A repeated ID with *different* answers fails the
build (C04).

## 4. Kestrel rebrand (not fixed by code)

Q1 has a new code, `14 = "Kestrel Bank"`, which isn't in the dictionary.
Code 4 goes from 51 respondents in September to 0. Code 14 has 49 once the
duplicates are removed (51 raw). Fieldline's notes say Kestrel Mutual began
trading as Kestrel Bank on 1 October. Whether that is one continuous series
is the account team's decision.

The build fails three ways: C05 (unknown code), C15 (customers vanish) and
C16 (partial trend pool). C16 matters. Without it, the Trend sheet would
print **−0.6** for Kestrel on a base of 98, built from August and September
only, with no `*` to warn anyone. Evidence:
`output/checks_202610_run1_before_kestrel_decision.txt`.

I recorded the likely decision **provisionally** in `config/bank_codes.yml`:
code 14 joins Kestrel Mutual. C20 warns until it's confirmed. Kestrel
October is base 44, NPS 7.8.

## 5. What changed

- `src/build_report.py --month YYYY-MM` builds the workbook. Any FAIL exits 1
  and writes no workbook.
- 20 checks (`src/checks/`) run before any figure, each saying what's wrong
  and what to do.
- One path (`pipeline.run_month`) feeds both the workbook and the Streamlit
  app, which shows failures in place of the figures.
- Each good build saves a fingerprint of every month, so the next delivery
  is warned if history changes (C19).
- 123 tests, including September's spec figures and the app matching the
  workbook.

## 6. Assumptions

All 22 are in `writing/assumptions.md`, each with the question I'd have
asked, and the open questions are listed together at the top. Key ones: rounding is half away from zero, on the printed figure
only. October's change is against September recalculated (21.1), not the
published 13.3. Trend suppresses on the pooled base. Check thresholds are
judgement calls.

## 7. Next, with more time

1. Reissue September (account team's decision), and diff earlier reports
   sent to the client with `src/diff_workbook.py`.
2. Get Sam's answer on Kestrel, then delete the `provisional:` line.
3. Ask Fieldline for the September `.sav`, so October's history is checked
   rather than taken on trust.
4. Run it unattended (README), and show the Satisfied % base.
