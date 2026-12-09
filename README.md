# Corvale Bank: Brand NPS Tracker

Builds the monthly Brand NPS Tracker workbook from Fieldline's SPSS file,
checking the data first, and shows the same figures in a Streamlit app.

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

1. Windows Task Scheduler runs a small watcher on the folder Fieldline deliver to.
2. When a new `.sav` lands, it copies it to `data/` and runs `python src/build_report.py`. With no `--month`, this builds the latest month.
3. Exit 1 or 2: email the check log to the reporting team. Nothing goes to the client.
4. Exit 0: copy the workbook and log to a review folder for analyst sign-off before sending.
5. A WARN in the log, such as C19 for past months changing, goes in that email too.
6. `output/history/` persists between runs, because it's the baseline for C19.
7. Changes to `config/bank_codes.yml` go through a reviewed commit, so every mapping decision has an audit trail.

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
