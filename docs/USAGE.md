# Using the build and the app

Back to the [README](../README.md).

- [Build the workbook](#build-the-workbook)
- [Run the app](#run-the-app)
- [Run the tests](#run-the-tests)
- [When a check fails: the Kestrel example](#when-a-check-fails-the-kestrel-example)

All commands run from the repo root with the environment activated. Without
activating, call `.venv\Scripts\python.exe` / `.venv\Scripts\streamlit.exe`
(Windows) or `.venv/bin/python` / `.venv/bin/streamlit` (macOS / Linux).

## Build the workbook

```
python src/build_report.py                   # latest month in the file (October 2026)
python src/build_report.py --month 2026-09   # any month in the file, as YYYY-MM
```

It runs every check first, then writes to `output/`:

| File | What it is |
|---|---|
| `Corvale NPS Tracker - Oct 2026.xlsx` | The workbook, in the template's layout |
| `checks_202610.txt` | The check log, written on every run, pass or fail |
| `history/202610.json` | A fingerprint of this delivery, which the next one is compared with (check C19) |

It stops with an exit code when something is wrong:

| Exit | Meaning |
|---|---|
| 0 | All checks passed or only warned. Workbook written. |
| 1 | A check failed. No workbook is written, and any old one for that month is deleted. |
| 2 | An input file is missing or the config is invalid. |

To see the exit code of the last run:

| Terminal | Command |
|---|---|
| PowerShell | `$LASTEXITCODE` |
| Command Prompt | `echo %ERRORLEVEL%` |
| macOS / Linux / Git Bash | `echo $?` |

Options:

| Option | Default |
|---|---|
| `--month YYYY-MM` | the latest month in the file |
| `--data PATH` | the newest `.sav` in `data/` |
| `--config PATH` | `config/bank_codes.yml` |
| `--template PATH` | `inputs/Corvale NPS Tracker - TEMPLATE.xlsx` |
| `--out FOLDER` | `output/` |

Building into `output/` overwrites the outputs submitted with this repo. To try
it without touching them, use a scratch folder, for example `--out output/try`.

Each entry in the check log says what the check looks for, why it matters, and
whether it reads the whole file or only the report month, then gives the result
and, for a FIXED, WARN or FAIL, what to do.

## Run the app

```
streamlit run src/app.py
```

Then open http://localhost:8501.

- **Month selector:** pick any month in the file.
- **Checks:** shown at the top. Click a check to see what it looks for, why it
  matters, and its scope. Most checks read the whole file, so they look the
  same whatever month is picked.
- **Summary:** the figures for the chosen month. If any check fails, the
  failures are shown in place of the figures.

The app calls the same `pipeline.run_month` as the build, so the two can't
disagree. It only reads; it never writes a workbook, log or history file.

## Run the tests

```
python -m pytest
```

You should see `123 passed`. `pytest.ini` puts `src/` on the path, so run it
from the repo root. The tests pin the key figures, such as Corvale's September
NPS of 21.1 done to the spec (13.3 was sent), and check that the app and the
workbook show the same numbers.

## When a check fails: the Kestrel example

October first failed on C05, C15 and C16. Q1 had a new code, 14 "Kestrel
Bank", and code 4 had emptied. That log is kept in
`output/checks_202610_run1_before_kestrel_decision.txt`.

The fix is a decision, not code. It's recorded in `config/bank_codes.yml`,
where code 14 joins Kestrel Mutual. A `provisional:` note keeps check C20
warning until the account team confirms. Then delete that line and rebuild.

To see the failure again, build with Kestrel as `codes: [4]` and no
`provisional:` block, using a copy of the config:

```
python src/build_report.py --config path/to/your_copy.yml --out output/try
```
