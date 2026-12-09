# Project overview

Back to the [README](../README.md).

- [What to look at](#what-to-look-at)
- [Project layout](#project-layout)
- [Did not get to](#did-not-get-to)

## What to look at

The October 2026 outputs are already in the repo, so you can read them without
running anything.

| Brief asks for | Where |
|---|---|
| October workbook | `output/Corvale NPS Tracker - Oct 2026.xlsx` |
| Check output for October | `output/checks_202610.txt`, and the first failed run in `output/checks_202610_run1_before_kestrel_decision.txt` |
| Reply to the account manager | `writing/reply_to_sam.md` |
| Technical note | `writing/technical_note.md` |
| Assumptions and questions | `writing/assumptions.md` |
| September sent vs rebuilt | `output/sep_2026_diff.txt`, `output/sep_rebuild/` |

## Project layout

```
src/
    data.py            load the .sav, data dictionary and bank_codes.yml
    calculations.py    every figure: NPS, Satisfied %, change, trend, suppression
    pipeline.py        run_month: load -> check -> calculate (shared by build and app)
    build_report.py    command line: writes the workbook and check log
    app.py             Streamlit page: displays what run_month returns
    diff_workbook.py   compares two workbooks cell by cell
    checks/            the 20 checks, one module per kind, plus their descriptions
config/
    bank_codes.yml     which main_bank codes make up each brand row
data/                  the supplied .sav (the newest .sav here is used)
inputs/                the rest of the exercise pack: brief, spec, dictionary, template, Sep workbook
tests/                 pytest suite
output/                generated October workbook, check logs, history, September evidence
writing/               reply to the account manager, technical note, assumptions
docs/                  these documents and PLAN.md, the implementation plan
.streamlit/config.toml turns off Streamlit's usage statistics
```

The rule from the brief: each calculation lives in one place.
`build_report.py` and `app.py` only display what `pipeline.run_month` returns;
neither calculates a figure.

## Did not get to

- **Kestrel is not confirmed.** It's mapped provisionally. The account team
  must decide, and say whether to rename the row.
- **No history baseline before October.** There's no September `.sav` in the
  pack, so C19 can only warn this time.
- **Earlier reports weren't diffed**, because only September's is in the
  pack. They were probably wrong the same way.
- **The Satisfied % base isn't shown.** It suppresses on its own base, but
  the template has no column for it.
- **The data dictionary isn't updated for code 14.** It's RFI's file, so C06
  keeps warning.
- **Check thresholds aren't validated with Fieldline.** They're judgement
  calls (assumptions 14 and 15).
- **No Excel formatting.** Values are right, but there are no number formats,
  so 24.0 shows as 24.
- **No CI, scheduler or email alerting**, only the plan in the README.
- **No Trend view in the app.** The brief asks for Summary only.
