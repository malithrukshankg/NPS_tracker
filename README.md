# Corvale Bank: Brand NPS Tracker

Builds the monthly Brand NPS Tracker workbook from Fieldline's SPSS file,
checking the data first, and shows the same figures in a Streamlit app.

The October 2026 outputs are already in the repo:

- [October 2026 workbook](output/Corvale%20NPS%20Tracker%20-%20Oct%202026.xlsx)
- [Check output for October](output/checks_202610.txt)

The written pieces:

- [Reply to the account manager](writing/reply_to_sam.md)
- [Technical note](writing/technical_note.md)
- [Assumptions and open questions](writing/assumptions.md)

## Run it locally

You need Python 3.10 or later. Run everything from the repo folder. The data
and the exercise pack are already in the repo.

### 1. Set up

**Windows: PowerShell**

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Windows: Command Prompt**

```bat
py -3 -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

In a new terminal, run only the activate line again.

### 2. Build the report

```
python src/build_report.py
```

This runs the checks, then writes the October 2026 workbook and the check log
to `output/`. If a check fails, it stops and writes no workbook. Use
`--month 2026-09` to build another month.

### 3. Run the app

```
streamlit run src/app.py
```

Then open http://localhost:8501. Pick a month to see the checks and the
Summary figures.

Page stuck on grey bars? It's a stale browser cookie:
[how to fix it](docs/TROUBLESHOOTING.md#the-app-shows-only-grey-placeholder-bars).

## Running unattended each month

1. A scheduled job on the Windows server watches the folder the supplier
   delivers to.
2. When a new data file arrives, the job copies it in and runs the build. The
   month is read from the data, not from today's date.
3. Checks run first. If any fail, no report is produced and the reporting team
   is emailed the log — nothing reaches the client.
4. If they pass, the workbook and its log go to a review folder and the team
   is emailed to say it is ready for sign-off, with any warnings in that email.
5. Each run archives the delivered file and the figures produced, so any month
   already sent can be reproduced and the next run can tell whether earlier
   months have changed.
6. Re-running a month is safe and overwrites its output.

## AI tools used

Claude Code (Anthropic), throughout: reading the pack and planning, writing
the code and tests, investigating the data (for example reproducing the 13.3
and 4.8 figures), and drafting the written pieces and docs. Every figure
quoted in the writing comes from running this code, and the tests pin the key
ones.

## More

- [Using the build and the app](docs/USAGE.md): options, exit codes, outputs, tests, the Kestrel example
- [Test with your own .sav file](docs/TESTING_YOUR_OWN_FILE.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Project overview](docs/PROJECT.md): where the deliverables are, project layout, what I did not get to
- [Implementation plan](docs/PLAN.md)
