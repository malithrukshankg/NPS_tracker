# Corvale Bank: Brand NPS Tracker

Builds the monthly Brand NPS Tracker workbook straight from Fieldline's SPSS
file. It checks the data and the figures before anything is written, and shows
the same figures in a one-page Streamlit app. Any month in the file can be
built, not only October 2026.

The October 2026 outputs are already in `output/`, so you can read them
without running anything. See [What to look at](#what-to-look-at).

## Contents

- [Run it locally](#run-it-locally)
- [Build the workbook](#build-the-workbook)
- [Run the app](#run-the-app)
- [Run the tests](#run-the-tests)
- [Compare September: sent vs rebuilt](#compare-september-sent-vs-rebuilt)
- [When a check fails: the Kestrel example](#when-a-check-fails-the-kestrel-example)
- [Test with your own .sav file](#test-with-your-own-sav-file)
- [Troubleshooting](#troubleshooting)
- [Project layout](#project-layout)
- [What to look at](#what-to-look-at)
- [Running unattended each month](#running-unattended-each-month)
- [AI tools used](#ai-tools-used)
- [Did not get to](#did-not-get-to)

## Run it locally

### 1. Requirements

- Python 3.10 or later (tested on 3.14)
- No compiler, database or other services. Every dependency installs from a
  wheel, so it runs on Windows Server as well as a laptop.

### 2. Create an environment and install

Open a terminal in the repo folder, then follow the block for your terminal.
Only the activate command differs between them.

**Windows: PowerShell** (the prompt looks like `PS C:\...>`)

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell says running scripts is disabled, run this once, then activate
again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**Windows: Command Prompt** (the prompt looks like `C:\...>`)

```bat
py -3 -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

Don't use `Activate.ps1` in Command Prompt: it opens the script in Notepad
instead of running it.

**macOS / Linux / Git Bash**

```bash
python3 -m venv .venv
source .venv/bin/activate          # Git Bash on Windows: source .venv/Scripts/activate
pip install -r requirements.txt
```

Once activated, the prompt starts with `(.venv)`. In a new terminal window,
run only the activate line again; there's no need to reinstall.

`requirements.txt` holds `pyreadstat`, `pandas`, `openpyxl`, `streamlit`,
`PyYAML` and `pytest`.

**Every command after this is the same in PowerShell, Command Prompt and
macOS/Linux**, as long as the environment is activated and you're in the repo
folder. Paths are written with `/`, which works in all of them.

Without activating, you can call the environment's programs directly:

| What it does | PowerShell or Command Prompt | macOS / Linux |
|---|---|---|
| Runs every check, then builds the Excel workbook and check log for the latest month into `output/` ([Build the workbook](#build-the-workbook)) | `.venv\Scripts\python.exe src/build_report.py` | `.venv/bin/python src/build_report.py` |
| Starts the Streamlit app at http://localhost:8501: pick a month, see the checks and the Summary figures ([Run the app](#run-the-app)) | `.venv\Scripts\streamlit.exe run src/app.py` | `.venv/bin/streamlit run src/app.py` |

### 3. The supplied files are already in place

The exercise pack is included in the repo, so there's nothing to copy:

```
data/
    Corvale Consumer Pulse Oct26.sav                       the survey data
inputs/
    data_dictionary.csv                                    used by the build and the app
    Corvale NPS Tracker - TEMPLATE.xlsx                    used by the build
    Corvale NPS Tracker - Sep 2026 (sent to client).xlsx   used by the September comparison
    BRIEF, report_spec, email, fieldwork notes             the rest of the pack, for reference
```

The newest `.sav` in `data/` is used, so next month's file can be dropped in
without renaming anything.

### 4. Check it works

```
python -m pytest
```

You should see `123 passed`.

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

`pytest.ini` puts `src/` on the path, so run it from the repo root. The tests
pin the key figures, such as Corvale's September NPS of 21.1 done to the spec
(13.3 was sent), and check that the app and the workbook show the same numbers.

## Compare September: sent vs rebuilt

This answers the account manager's question "can I trust what we sent in
September?" It rebuilds September from the October delivery, then compares
it with the workbook the client received, cell by cell.

```
python src/build_report.py --month 2026-09 --out output/sep_rebuild
python src/diff_workbook.py "inputs/Corvale NPS Tracker - Sep 2026 (sent to client).xlsx" "output/sep_rebuild/Corvale NPS Tracker - Sep 2026.xlsx" --out output/sep_2026_diff.txt
```

The result is in `output/sep_2026_diff.txt`. 36 of 42 Summary figures and all
78 Trend figures differ. Satisfied % matches, which pins the error to how
"don't know" was handled at Q2. `diff_workbook.py` calculates nothing; it only
compares the values in two finished workbooks.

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

## Test with your own .sav file

You can run the build and the app on a `.sav` of your own, for example one
with a bank code that isn't in the config. Nothing in the code or config needs
to change.

### What the file needs

- The variables listed in `inputs/data_dictionary.csv`, with the same names.
  All of them are numeric codes except `int_date`. A missing or renamed
  variable stops the build at check C01, before any other check runs.
- `wave_month` as `YYYYMM`. The latest month in the file is the one reported.
- Codes, not labels, as in the supplied file: `main_bank` 1-5 or 97,
  `nps_rec` 0-10 or 99, `sat_overall` 1-5 or 99.
- Don't know stored as the value **99**, not as a blank. If you make the file
  with `pyreadstat`, read it with `user_missing=True` and write it back with
  `missing_ranges=meta.missing_ranges`. Otherwise every don't-know becomes a
  blank, and C07 fails whatever else you changed.

### Steps

**1. Copy the file into `data/`.**

**2. Make it the newest file there.** The build and the app use the `.sav` in
`data/` with the newest *modified* time, not the one added last. Copying a
file keeps its old modified time, so the supplied October file can still win.
Set the time to now:

| Terminal | Command |
|---|---|
| PowerShell | `(Get-Item "data/your_file.sav").LastWriteTime = Get-Date` |
| Command Prompt | `copy /b "data\your_file.sav"+,, "data\your_file.sav"` |
| macOS / Linux / Git Bash | `touch "data/your_file.sav"` |

**3. Build into a scratch folder:**

```
python src/build_report.py --out output/try
```

Keep `--out output/try`. Without it, the build writes into `output/` and
replaces the submitted October outputs. A successful build would also replace
`output/history/202610.json`, which the next real delivery is compared with
(check C19).

**4. Check the right file was used.** The first lines of the output and the
check log say `Data file: <name>`. If it names the supplied October file, go
back to step 2.

**5. Read the result.** The exit code says whether the build passed (see
[Build the workbook](#build-the-workbook)). `output/try/checks_YYYYMM.txt`
says which check caught what, why it matters and what to do.

**6. Optionally, open the app:** `streamlit run src/app.py`. The file name is
shown above the checks, and any failures show in place of the figures. The
app only reads, so it changes nothing on disk.

**7. Remove your file from `data/` afterwards.** Until you do, every build
and app run uses it.

To skip steps 1, 2, 4 and 7, leave the file where it is and pass it directly.
This works for the build only, because the app has no `--data` option:

```
python src/build_report.py --data "path/to/your_file.sav" --out output/try
```

### What to expect

| Change in your file | Result |
|---|---|
| A `main_bank` code not in `config/bank_codes.yml`, in the report month or the 14 months before it | **C05 FAIL**, exit 1, no workbook. The log names the code, its label and how many people have it each month. |
| The same, but only in months more than 14 months back | C05 WARN. The workbook is still written. |
| A new code replacing an existing one (that bank drops to 0) | C05 FAIL, with "looks like a renamed brand". C15 also fails. |
| A label that differs from `inputs/data_dictionary.csv` | C06 WARN |
| Don't know saved as blank instead of 99 | C07 FAIL, exit 1 |
| No changes to the October data | Same as the October run: exit 0, C03 FIXED (40 duplicates removed), C06, C19 and C20 WARN. |

C19 (past months changed) only ever warns. It compares your file with a
saved *earlier* delivery. If your file ends in October 2026, nothing earlier
is on record, so it gives the same "no earlier delivery" warning as the real
run.

To resolve an unmapped code, copy `config/bank_codes.yml` and add the code to
a brand's `codes:` list, as in
[the Kestrel example](#when-a-check-fails-the-kestrel-example). Then rebuild
with `--config path/to/your_copy.yml`.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Activate.ps1 cannot be loaded because running scripts is disabled` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or skip activating and call `.venv\Scripts\python.exe` and `.venv\Scripts\streamlit.exe` directly. |
| `Activate.ps1` opens in Notepad | You're in Command Prompt, not PowerShell. Use `.venv\Scripts\activate.bat`. |
| `No .sav file found in data` | The `.sav` is missing from `data/`. It's in the repo, so check the clone is complete. |
| Your own `.sav` is in `data/` but the log says `Data file: Corvale Consumer Pulse Oct26.sav` | Your file's modified time is older than the supplied file's. See step 2 of [Test with your own .sav file](#test-with-your-own-sav-file). |
| Exit 2, or the app says "Can't load the data" | A file in `inputs/` is missing, or `config/bank_codes.yml` has a typo. The message names the file. |
| The app shows only grey placeholder bars | Usually a stale Streamlit cookie, often left by another Streamlit app on `localhost` (browsers share cookies across ports). Delete the cookies for `localhost`, or open http://127.0.0.1:8501 or an incognito window. Run one Streamlit app at a time. |
| `ModuleNotFoundError` when running a script | Run commands from the repo root, with the environment activated. |
| Port 8501 is already in use | Another Streamlit is running. Stop it with Ctrl+C, or run `streamlit run src/app.py --server.port 8502`. |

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
tests/                 pytest suite
output/                generated October workbook, check logs, history, September evidence
writing/               reply to the account manager, technical note, assumptions
docs/PLAN.md           the implementation plan
.streamlit/config.toml turns off Streamlit's usage statistics
```

The rule from the brief: each calculation lives in one place.
`build_report.py` and `app.py` only display what `pipeline.run_month` returns;
neither calculates a figure.

## What to look at

| Brief asks for | Where |
|---|---|
| October workbook | `output/Corvale NPS Tracker - Oct 2026.xlsx` |
| Check output for October | `output/checks_202610.txt` (and the run 1 log above) |
| Reply to the account manager | `writing/reply_to_sam.md` |
| Technical note | `writing/technical_note.md` |
| Assumptions and questions | `writing/assumptions.md` |
| September sent vs rebuilt | `output/sep_2026_diff.txt`, `output/sep_rebuild/` |

## Running unattended each month

1. Windows Task Scheduler runs a small watcher on the folder Fieldline deliver to.
2. When a new `.sav` lands, it copies it to `data/` and runs `python src/build_report.py`. With no `--month`, this builds the latest month.
3. Exit 1 or 2: email the check log to the reporting team. Nothing goes to the client.
4. Exit 0: copy the workbook and log to a review folder for analyst sign-off before sending.
5. A WARN in the log, such as C19 for past months changing, goes in that email too.
6. `output/history/` persists between runs, because it's the baseline for C19.
7. Changes to `config/bank_codes.yml` go through a reviewed commit, so every mapping decision has an audit trail.

## AI tools used

Claude Code (Anthropic), used throughout:

- reading the pack and drafting the implementation plan;
- writing the code and tests step by step;
- investigating the data, for example reproducing the 13.3 and 4.8 figures;
- drafting the written pieces;
- adding the check descriptions to the app and the check log, and drafting this README.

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
