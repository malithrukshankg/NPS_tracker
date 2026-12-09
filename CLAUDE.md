# Corvale Bank — Brand NPS Tracker

Take-home exercise for RFI Global (Full Stack Developer, Internal Engineering).
All data is synthetic. Build time box: 30–60 minutes.

## Read these first

| File | What it is | When to read it |
|---|---|---|
| `inputs/BRIEF.md` | The assignment. Six deliverables, ground rules, what to send back. | Before starting anything. **Authoritative on scope.** |
| `inputs/report_spec.md` | How every figure is defined. Sheet layout, rounding, suppression, weighting. | Before writing any calculation. **Authoritative on the numbers.** |
| `inputs/data_dictionary.csv` | Expected variables and codes. | When writing checks or interpreting a code. |
| `inputs/email_from_account_manager.txt` | Sam Okafor's email. The two concerns that triggered this. | Before writing the reply or the technical note. |
| `inputs/fieldwork_notes_oct26.txt` | Fieldline's notes for October. Explains both data defects. | When investigating. Short and load-bearing. |
| `inputs/Corvale NPS Tracker - TEMPLATE.xlsx` | Empty report layout. | When writing the workbook. |
| `inputs/Corvale NPS Tracker - Sep 2026 (sent to client).xlsx` | Last month's report as the client received it. Hand-built. | As the diff target for "can we trust September?" |
| `data/Corvale Consumer Pulse Oct26.sav` | October delivery. Holds all months Jul 2025 – Oct 2026. | The only data source. |
| `writing/assumptions.md` | Running log of assumptions and questions. | Append to it as you go. Do not batch at the end. |

Where this file and `inputs/report_spec.md` disagree, **the spec wins** — and
fix this file.

`data/` and `inputs/` are RFI's files. They are committed to the repo so a
tester can clone and run with no setup. Read them normally, but don't edit them.

## What we are building

RFI run a monthly consumer survey for Corvale Bank, a fictional retail bank.
Fieldline deliver an SPSS `.sav` each month; an analyst hand-builds an Excel
report that goes to the client. We are replacing that manual build with Python
and adding checks so data problems are caught by code, not by the client.

Six deliverables, listed in `inputs/BRIEF.md` under "What we would like you to
do" and "What to send back". All six are required. The two written pieces and
the check output carry as much weight as the code.

## Non-negotiable architecture rule

From the brief: *"The app and the workbook must take their figures from the
same code, so each calculation lives in one place."*

`src/build_report.py` and `src/app.py` are thin. Neither computes an NPS.
If a figure can be computed in two places, the design is wrong.

## Calculation summary

Full definitions in `inputs/report_spec.md`. The parts most often got wrong:

- Percentages weighted by `weight`; bases are **unweighted** respondent counts.
- Promoters 9–10, Passives 7–8, Detractors 0–6. NPS = Promoters % − Detractors %.
- `nps_rec` don't-know is excluded from the base **and** from every NPS figure.
  Same for `sat_overall` in Satisfied %.
- Base under 30 → `*` in every figure except the base.
- Trend pools **respondents**, not monthly scores: a 3-month NPS is computed
  over all respondents of the three months combined, never as an average of
  three monthly NPS values.
- Everything recalculated from the current file each run. Nothing carried
  forward from last month's workbook.
- Header shows the data month, never the build date.

## Verified findings in the October data

Checked against the `.sav` directly. Evidence belongs in the technical note.

1. **Duplicate rows.** October has 490 rows; every other month has exactly 450.
   40 `resp_id` values appear twice as fully identical rows, all dated
   14–15 Oct — matching Fieldline's note about the re-sent upload. October
   weight sum is 489.67 against 450.00 elsewhere. Corvale takes 16 of the 40.
   → **Safe to auto-fix** (drop exact duplicates). Always report it.

2. **Kestrel rebrand.** `main_bank` carries a new code `14 = "Kestrel Bank"`,
   absent from the data dictionary. Code 4 (Kestrel Mutual) falls from 51 in
   September to **0** in October; code 14 holds 51. This is why the Kestrel row
   suppresses.
   → **Do NOT auto-fix.** Whether Kestrel is reported as one continuous series
   through the rebrand is the account team's decision. Fail the build, explain
   in plain words, resolve through `config/bank_codes.yml`.

3. **The September report already sent to the client is wrong.** Its figures
   match a calculation that counts don't-know as a **detractor** and keeps
   those respondents in the base. Corvale September — report: base 120,
   P 42.9, Pa 27.5, D 29.6, NPS 13.3. Spec-correct: base 111, P 45.9, Pa 29.4,
   D 24.7, **NPS 21.1**. Same error on the Trend sheet (3m to Sep-26 prints
   16.9; spec-correct 24.2). Satisfied % is correct, so only Q2 is affected.
   → The 13.3 → 4.8 comparison in Sam's email compares two figures both built
   the wrong way. This should lead the technical note.

4. **The Trend sheet would hide the Kestrel problem.** Pooling Aug+Sep+Oct
   keeps the Kestrel base near 100, so suppression never fires and the cell
   prints a normal-looking number computed from two months instead of three.
   A wrong figure that looks right. Argues for checking the input data, not
   the output.

## Stack

Python 3.10+, `pyreadstat`, `pandas`, `openpyxl`, `streamlit`, `argparse`,
`PyYAML`. Nothing else. No database, no web framework, no CLI library, no
test framework beyond `pytest` if time allows. Target environment is Windows
Server — avoid anything needing compilation.

Read the `.sav` with `apply_value_formats=False` and work in numeric codes;
the spec is written in codes. Use `meta.variable_value_labels` for validation
and display — that is where an unannounced code change shows up.

## Scope discipline — this is being marked

From the brief: *"We would rather see clear thinking and an honest list of what
you did not get to than a polished result that took an afternoon."*

- Stop at 60 minutes of build time.
- Build this report, not a framework for any tracker study.
- The Streamlit app is thin: month selector, Summary figures, checks at top.
  No download button, no file uploader, no auth, no styling.
- No fussing over Excel formatting. Right numbers in the right cells wins.
- Append to `writing/assumptions.md` as decisions are made, never in a batch
  at the end. *"The question you would have asked is worth as much as the
  answer."*
- Keep an explicit "did not get to" list. It is a scored deliverable, not an
  apology.
- The README must state which AI tools were used and for what. The brief asks
  for this directly, and the interview will probe the code line by line.

## Layout

```
src/        data.py  calculations.py  pipeline.py  build_report.py  app.py
            diff_workbook.py  (sent vs rebuilt workbook, cell by cell)
src/checks/ one module per kind of check; __init__.py re-exports the API
            (base, structure, duplicates, codes, weights, coverage,
             report, history, runner)
config/     bank_codes.yml   (Kestrel code 14 mapped, provisional)
docs/       PLAN.md          (implementation plan, with what changed)
            USAGE.md  TESTING_YOUR_OWN_FILE.md  TROUBLESHOOTING.md
            PROJECT.md       (deliverables, layout, did not get to)
.streamlit/ config.toml      (usage statistics off)
data/       supplied .sav            (RFI's file, committed)
inputs/     brief, spec, dictionary, template, Sep workbook, emails (RFI's files, committed)
output/     generated workbook + check logs, history/, sep_rebuild/, sep_2026_diff.txt
writing/    reply_to_sam.md  technical_note.md  assumptions.md
tests/      support.py holds PRE_DECISION_CONFIG (the config before Kestrel)
README.md   short: set up, build, run the app, unattended run, AI tools, links to docs/
```
