# Corvale Bank: Brand NPS Tracker

Builds the monthly Brand NPS Tracker workbook straight from Fieldline's SPSS
file, checks the data and figures first, and shows the same figures in a
one-page Streamlit app. Any month in the file can be built, not only October.

## Setup (Windows, PowerShell)

```powershell
py -3 -m venv .venv            # Python 3.10+; tested on 3.14
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Put the supplied files where the code expects them. Both folders are gitignored.

- `data/Corvale Consumer Pulse Oct26.sav`. The newest `.sav` in `data/` is used.
- `inputs/`: `data_dictionary.csv` and `Corvale NPS Tracker - TEMPLATE.xlsx`.

## Build the workbook

```powershell
python src/build_report.py --month 2026-10   # or leave out --month for the latest month
```

| Exit | Meaning |
|---|---|
| 0 | All checks passed or only warned. Workbook written. |
| 1 | A check failed. No workbook is written, and any old one for that month is deleted. |
| 2 | An input file is missing or the config is invalid. |

It writes to `output/`:

- `Corvale NPS Tracker - Oct 2026.xlsx`
- `checks_202610.txt`, the check log, written on every run, pass or fail
- `history/202610.json`, the fingerprint the next delivery is compared with

Options: `--data`, `--config`, `--template`, `--out`.

## Run the app

```powershell
streamlit run src/app.py
```

The app has a month selector, the checks at the top, then the Summary
figures. If a check fails, the failures are shown in place of the figures.
The app uses the same `pipeline.run_month` as the build, and writes nothing.

## Tests

```powershell
python -m pytest
```

## When a check fails: the Kestrel example

October first failed on C05, C15 and C16. Q1 had a new code, 14 "Kestrel
Bank", and code 4 had emptied. That log is kept in
`output/checks_202610_run1_before_kestrel_decision.txt`. The fix is a
decision, not code. It is recorded in `config/bank_codes.yml`, where code 14
joins Kestrel Mutual. A `provisional:` note keeps check C20 warning until the
account team confirms. Then you delete that line and rebuild.

## Running unattended each month

1. Windows Task Scheduler runs a small watcher on the folder Fieldline deliver to.
2. When a new `.sav` lands, it copies it to `data/` and runs `python src/build_report.py`. With no `--month`, this builds the latest month.
3. Exit 1 or 2: email the check log to the reporting team. Nothing goes to the client.
4. Exit 0: copy the workbook and log to a review folder for analyst sign-off before sending.
5. A WARN in the log, such as C19 for past months changing, goes in that email too.
6. `output/history/` persists between runs, because it's the baseline for C19.
7. Changes to `config/bank_codes.yml` go through a reviewed commit, so every mapping decision has an audit trail.

## What to look at

| Brief asks for | Where |
|---|---|
| October workbook | `output/Corvale NPS Tracker - Oct 2026.xlsx` |
| Check output for October | `output/checks_202610.txt` (and the run-1 log above) |
| Reply to the account manager | `writing/reply_to_sam.md` |
| Technical note | `writing/technical_note.md` |
| Assumptions and questions | `writing/assumptions.md` |
| September sent vs rebuilt | `output/sep_2026_diff.txt`, `output/sep_rebuild/` |

Code: `src/data.py` (loading), `src/calculations.py` (every figure),
`src/checks/` (the 20 checks), `src/pipeline.py` (load → check → calculate),
`src/build_report.py` and `src/app.py` (thin outputs), and
`src/diff_workbook.py` (compares two workbooks cell by cell).

## AI tools used

Claude Code (Anthropic), used throughout:

- reading the pack and drafting the implementation plan;
- writing the code and tests step by step;
- investigating the data, for example reproducing the 13.3 and 4.8 figures;
- drafting the written pieces.

Every figure quoted in the writing comes from running this code against the
`.sav`, and the test suite pins the key ones.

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
- **No CI, scheduler or email alerting**, only the plan above.
- **No Trend view in the app.** The brief asks for Summary only.
