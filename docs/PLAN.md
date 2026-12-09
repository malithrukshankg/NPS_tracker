# docs/PLAN.md — Corvale Brand NPS Tracker: implementation plan

## Status

All steps (0–19) are done. 122 tests pass, and the October build exits 0
with the Kestrel mapping marked provisional. Nothing was cut from section 7.
The plan below is kept as it was written. Where the build differs, the
change and the reason are listed here.

| Plan said | What was built, and why |
|---|---|
| A6–A18 numbering | Assumptions were written as decisions were made, so `writing/assumptions.md` numbers them 1–21 in that order. |
| One `src/checks.py` | It was split into a `src/checks/` package (one module per kind of check), because the single file grew past 550 lines. `import checks` is unchanged. |
| C16 runs in `check_report`, after calculation | It runs with the data checks. October stops before any figure is calculated, so otherwise C16 would never appear in October's log. |
| C19: snapshot after any good build | The snapshot is saved only when the delivery's own latest month builds. Otherwise a September rebuild signed off the October delivery while October was still failing. |
| C18 tolerances compared exactly | A floating-point margin was added. 15.7 - (43.4 - 27.8) is 0.10000000000000142, which falsely failed October's Total market row. |
| `history_dir` argument and `check_report` stub in step 6 | Each was added with the step that uses it (13 and 12). |
| `Tee-Object` for the diff output | `diff_workbook.py --out` writes UTF-8. Windows PowerShell 5.1's Tee writes UTF-16. |
| Done-when `Select-String "FIXED.*40"` | The log puts the message on the line under the `[FIXED]` header, so search for `40 interviews` instead. |
| Run 2: "all others PASS" | C06 also warns. Code 14 isn't in the data dictionary, which is RFI's file and was left unedited. |
| (not in plan) | `tests/support.py` keeps the pre-decision config, so tests for the failure path still run after the decision. `.streamlit/config.toml` turns off usage statistics. |

Findings added during the build:

- Sam's 4.8 is reproduced exactly: the old method, run with the duplicates in.
- The September Trend sheet is wrong in all 78 cells.
- Northgate's and Harbourline's September change went the wrong way.

## Context

RFI hand-build a monthly Excel NPS report for Corvale Bank from Fieldline's
SPSS file. The October 2026 delivery has two defects: 40 duplicate interviews,
and an unannounced Kestrel code change (4 → 14). The September report already
sent to the client counts "don't know" as a detractor. We are replacing the
manual build with one Python calculation layer that feeds both an Excel
workbook and a Streamlit page, behind checks that stop the build in plain
words. Scope is `inputs/BRIEF.md` (six deliverables). Numbers follow
`inputs/report_spec.md`. The four findings in `CLAUDE.md` are taken as given.

---

## 1. Recorded layout (read from the xlsx XML; both files identical in structure)

Sheet names: **`Summary`**, **`Trend`** (in that order). No merged cells.

### Summary (`A1:H13`)
| Cell(s) | Content |
|---|---|
| `A1` | Title `Corvale Bank - Brand NPS Tracker` (style 1) |
| `A2` | `Data month: <month year>` → Sep file: `Data month: September 2026` |
| `A4:H4` | Headers: `Brand`, `Base (n)`, `Promoters %`, `Passives %`, `Detractors %`, `NPS`, `Change vs previous month`, `Satisfied %` |
| `A5`–`A9` | `Corvale Bank`, `Northgate Bank`, `Harbourline`, `Kestrel Mutual`, `Copperfield Bank` |
| `A10` | `Total market` |
| `B5:H10` | Figures (empty in template; numeric in Sep file) |
| `A11` | Empty styled cell, purpose unknown (left blank, see A11 below) |
| `A13` | Footer `Weighted. Report month only. * = base under 30, not shown.` |

### Trend (`A1:N13`)
| Cell(s) | Content |
|---|---|
| `A1` | Title `Corvale Bank - NPS trend (3-month rolling)` |
| `A2` | `Periods ending: <month year>` → Sep file: `Periods ending: September 2026` |
| `A4` | `Brand` |
| `B4:N4` | 13 period headers, oldest first, format `3m to Mon-YY` (Sep file: `3m to Sep-25` … `3m to Sep-26`) |
| `A5:A10` | Same six row labels as Summary |
| `B5:N10` | NPS only, no base shown |
| `A13` | Footer `Weighted NPS, three months pooled. * = base under 30, not shown.` |

The September Summary and Trend tables also confirm the error behind finding 3:
Total market base = 450, the full month, so don't-knows were kept in the base.

---

## 2. Spec ambiguities and the assumption taken

A1–A5 are already in `writing/assumptions.md` (weighted denominator, Satisfied
suppression, data-file resolution, Kestrel decision, missing October draft).
New ones to append:

- **A6 Rounding.** Round half away from zero to 1 dp, applied only to the final
  printed figure. NPS and Change are computed from unrounded values, so a
  printed NPS can differ from printed P − D by 0.1. *Reason:* "calculated the
  same way" reads as one unrounded calculation, and Python's `round()` uses
  banker's rounding, which an Excel analyst would not expect. *Would ask:*
  should NPS be computed from the rounded P and D?
- **A7 Change vs previous month.** `*` if either month's base is under 30. Blank
  if the previous month is not in the file (only July 2025). Always measured
  against the spec-correct previous month, so October is compared with 21.1 and
  never with the published 13.3.
- **A8 Trend suppression and short history.** Suppression on the Trend sheet
  uses the pooled 3-month base. A period whose three months are not all in the
  file is left blank. A full 13-period trend therefore exists only for report
  months Sep-26 and Oct-26, because the file starts in Jul-25. Earlier months
  still build.
- **A9 Total market** = every respondent with a valid score, whatever their
  `main_bank` code, unmapped codes included. The spec says "Everyone".
- **A10 Duplicates.** Fully identical rows are dropped automatically. A
  `resp_id` that repeats with different answers fails the build. The check runs
  over the whole file.
- **A11 Template cell `A11`** (empty, styled) is left blank. Its purpose is not
  given, and nothing internal goes on a client sheet. *Would ask:* is it meant
  for a note on the month?
- **A12 Kestrel row label** stays as the spec's `Kestrel Mutual` until the
  account team decides. Labels come from `config/bank_codes.yml`, so a rename
  needs no code change.
- **A13 Prior-month drift baseline.** Each successful build stores a per-month
  fingerprint (rows, weight sum, content hash) in `output/history/`. The first
  run has no baseline and gives a WARN. *Would ask Fieldline:* can we have the
  September `.sav` to backfill the baseline?
- **A14 Check scope.** Problems inside the months the requested report uses
  (report month back 14 months) are FAIL. The same problem in months outside
  that window is WARN. *Reason:* September can still be rebuilt while
  October's Kestrel question is open.
- **A15 SPSS missing values.** Read with `user_missing=True`. Otherwise
  pyreadstat turns the declared-missing 99 into NaN, and "don't know" becomes
  indistinguishable from a blank. A blank at `nps_rec`/`sat_overall` is a data
  error (FAIL), not a don't-know.
- **A16 Check thresholds** are judgement, not given: monthly weight sum within
  1% of the row count; month size within ±5% of the median month; weights
  inside 0.2–5; brand base falling by more than half; don't-know share moving
  more than 10 points. *Would ask Fieldline:* the weighting caps and the
  expected sample per month.
- **A17 Output file name** `Corvale NPS Tracker - Oct 2026.xlsx`, mirroring the
  September file.
- **A18 Default month.** With no `--month`, the build uses the latest
  `wave_month` in the file (needed for unattended runs).

---

## 3. Architecture: the single calculation boundary

```
.sav ─► data.py (load, config, months) ─► checks.check_data (FIXED dedupe, FAIL/WARN)
                                              │ clean_df
                                              ▼
                                   calculations.compute_report ─► Report
                                              │
                                   checks.check_report (arithmetic)
                                              ▼
                         pipeline.run_month(month) ─► MonthRun{checks, report|None}
                              ▲                                    ▲
               build_report.py (CLI)                        app.py (Streamlit)
   writes check log; if failed → exit 1,       renders checks; if failed → st.error
   delete stale xlsx; else map                  in place of figures; else
   report.summary_frame()/trend_frame()         st.dataframe(report.summary_frame())
   onto template cells; write history snapshot
```

- **The boundary is `pipeline.run_month()` → `Report`.** All rounding,
  suppression (`*`) and labelling happen inside `calculations.py`, so
  `Report.summary_frame()` holds exactly the strings and numbers that are
  printed.
- `build_report.py` only maps frame cells to template cells (`B5:H10`,
  `B4:N4`, `B5:N10`, `A2`, `A5:A9`) and handles files and exit codes. `app.py`
  only renders. Neither imports pandas maths or computes a percentage.
- Both entry points call the same `run_month`, so check gating is identical
  too. I'm adding `src/pipeline.py`, a file not in CLAUDE.md's layout. *Reason:*
  load → check → compute → check must live in one place, and neither
  `checks.py` nor `calculations.py` should own the other's sequence. CLAUDE.md
  layout gets updated in step 19.
- Checks use `calculations.row_masks()` to group respondents into brand rows.
  They never re-implement the grouping.

---

## 4. Check list

Severity: **FAIL** stops the build, writes no workbook and blanks the app
figures. **WARN** builds but is shown and logged. **FIXED** means the code
corrected the data and logged it. **PASS** is listed too. "Window" means the
months the report uses: report month back 14 months.

| ID | Asserts | Sev | Plain-English message (template) | Suggested action |
|---|---|---|---|---|
| C01 required_variables | Every dictionary variable is present and numeric | FAIL | "The data file is missing {cols}. The report can't be built without them." | Ask Fieldline to re-deliver. Don't rename columns by hand. |
| C02 report_month_present | The requested month has rows | FAIL | "There are no interviews for {October 2026} in {file}. The file covers {Jul 2025} to {Oct 2026}." | Check `--month`, or that this is the right delivery. |
| C03 exact_duplicates | No fully identical rows | FIXED | "{40} interviews appeared twice as identical copies ({Oct 2026}, interview dates {14–15 Oct}). The second copy of each was removed before any figure was calculated. {16} were Corvale customers." | Nothing needed to build. Tell Fieldline. Mention it in the technical note. |
| C04 conflicting_ids | `resp_id` unique after C03 | FAIL | "{n} respondent IDs appear more than once with different answers (e.g. {ids}). We can't tell which version is right." | Send the IDs to Fieldline. Rebuild from the corrected file. |
| C05 unmapped_bank_codes | Every `main_bank` code in the window is in `bank_codes.yml` (brands or `other_codes`) | FAIL in window / WARN outside | "Q1 (main bank) has code {14}, labelled '{Kestrel Bank}' in the file, for {51} people in {Oct 2026}. It isn't in our brand list, so they fall out of every brand row (they're still in Total market). In the same month code {4} ({Kestrel Mutual}) fell from {51} to {0}, which looks like a renamed brand." (The last sentence only appears when a mapped code drops to 0 that month.) | Ask the account team whether '{Kestrel Bank}' continues an existing row or is a new one. Record it in `config/bank_codes.yml` and rebuild. |
| C06 label_drift | Value and variable labels for `main_bank`, `nps_rec`, `sat_overall` match the dictionary | WARN | "Code {c} of {var} is labelled '{file}' in the file but '{dict}' in our data dictionary." / "The wording of {var} has changed: '{…}'." | Confirm with Fieldline. Update the dictionary if the change is intentional. |
| C07 score_ranges | `nps_rec` ∈ 0–10 ∪ {99} and `sat_overall` ∈ 1–5 ∪ {99} in the window, no blanks | FAIL | "{var} has {n} answers outside the allowed codes ({values}) in {months}." | Ask Fieldline. Don't recode by hand. |
| C08 other_codes | region, age_band, gender, prod_1–5 codes are in the dictionary | WARN | "{var} has unexpected codes {values} ({n} interviews). These aren't used in the report." | Pass on to Fieldline. |
| C09 weights_valid | `weight` present and > 0 in the window | FAIL | "{n} interviews in {months} have a missing, zero or negative weight." | Ask Fieldline to re-run weighting. |
| C10 weight_totals | Per month: weight sum within 1% of the row count, and within 2% of the median month's sum | WARN | "Weights for {month} add up to {489.7} across {n} interviews. Other months add up to about {450}." | Ask Fieldline whether the targets or the sample changed. |
| C11 extreme_weights | All weights between 0.2 and 5 | WARN | "{n} interviews in {month} have weights outside 0.2–5 (largest {x}). A few people are carrying a lot of the result." | Ask Fieldline for their weighting caps. |
| C12 interview_dates | `int_date` falls inside the calendar month of `wave_month` | WARN | "{n} interviews counted towards {month} were done outside that month ({dates})." | Ask Fieldline whether the month assignment is right. |
| C13 month_coverage | No gaps from the file's first month to the report month | FAIL in window / WARN outside | "There is no data for {months}. {Change vs previous month / these trend periods} can't be calculated." | Ask Fieldline whether the month was dropped from this delivery. |
| C14 month_sizes | Rows per month within ±5% of the median month (after C03) | WARN | "{month} has {n} interviews. Other months have about {450}." | Check the fieldwork notes, and ask Fieldline if they don't explain it. |
| C15 brand_presence | A brand with base ≥ 30 last month has base > 0 this month (FAIL), and hasn't fallen by more than half (WARN) | FAIL/WARN | "{Kestrel Mutual} had {51} respondents in {Sep 2026} and {0} in {Oct 2026}. A bank doesn't lose all its customers in a month. Usually the code changed in the file." | See C05/C06 and the fieldwork notes. Ask the account team before rebuilding. |
| C16 trend_pool_complete | Every brand with respondents in a trend period has them in all 3 pooled months | FAIL | "The 3-month figure for {brand} to {Oct-26} pools only {2} of 3 months ({Oct 2026} has none). It would print a normal-looking number built from less data." | Resolve the cause (usually C05). Never publish a partial pool. (This is finding 4.) |
| C17 dont_know_rate | Q2 don't-know share in the report month within 10 points of the previous 3-month average | WARN | "'Don't know' at Q2 is {x}% in {month}, against {y}% over the previous three months." | Ask Fieldline whether routing or wording changed. |
| C18 arithmetic | Per Summary row: P+Pa+D = 100 ±0.2; NPS = P−D ±0.1; Change = NPS − previous NPS ±0.15; brand bases + Other = Total base; no base exceeds the month's rows; `*` shown if and only if base < 30 (Summary and Trend) | FAIL | "Internal check failed for {row}: {detail}. This is a fault in the report code, not in the data." | Don't send. Raise it with the code maintainer. |
| C19 history_moved | Months before the latest one in this file match the fingerprint from the previous delivery | WARN | "{months} have changed since the {Sep 2026} delivery ({rows added/removed/answers changed}). Figures already sent for those months would now come out differently." / first run: "No earlier delivery on record to compare with." | Ask Fieldline why history changed. Tell the account team before sending if a published figure moves. |
| C20 provisional_mapping | No entry in `bank_codes.yml` carries `provisional:` | WARN | "{Kestrel Mutual} includes code {14} on a provisional basis: {note}. Waiting for the account team to confirm." | Get the decision confirmed and delete `provisional:`. |

C03 and C05 catch the October defects at source, and C15 and C16 catch them a
second way. C18 guards the code itself, and C19 guards against history being
rewritten.

---

## 5. Kestrel resolution workflow (end to end)

1. **Run 1:** `python src/build_report.py --month 2026-10` → C05 FAIL, C15 FAIL
   and C16 FAIL, C03 FIXED. Exit code 1.
   - Produces `output/checks_202610.txt`.
   - No workbook. Any stale `Corvale NPS Tracker - Oct 2026.xlsx` is deleted.
   - No history snapshot.
   - The app shows the same FAILs in place of figures.
   - Copy the log to `output/checks_202610_run1_before_kestrel_decision.txt`
     (**ships**, as evidence the check fires).
2. **Human decision.** The account team decides whether to treat Kestrel as one
   series, and what to call the row. In this exercise I record the decision I
   recommend on their behalf and flag it as provisional, because Sam isn't
   available. The decision is never made by code.
3. **Record** it by hand in `config/bank_codes.yml`:
   ```yaml
     - name: Kestrel Mutual
       codes: [4, 14]
       provisional: >-
         Code 14 "Kestrel Bank" = Kestrel Mutual rebranded 1 Oct 2026
         (Fieldline notes). One continuous series pending account-team
         confirmation. Recorded 2026-12-09.
   ```
   Commit it separately, with the reason in the message, so the decision has an
   audit trail.
4. **Run 2:** same command → exit code 0.
   - Produces `output/checks_202610.txt`: C03 FIXED, C19 WARN (no baseline),
     C20 WARN (provisional), all others PASS. **Ships.**
   - Produces `output/Corvale NPS Tracker - Oct 2026.xlsx`. **Ships.**
   - Produces `output/history/202610.json` (**ships**, as November's baseline).
5. When Sam confirms, delete `provisional:` (and rename the row if asked), then
   rebuild. C20 then passes.

---

## 6. Implementation steps

The commands assume the venv is activated (`.venv\Scripts\Activate.ps1`) in
PowerShell at the repo root. Each step ends with a passing "done when" check
and a commit.

### Step 0: Environment
- **Goal:** installable, importable stack on Windows.
- **Files:** `requirements.txt` (add `pytest`), `pytest.ini` (`pythonpath = src`, `testpaths = tests`).
- **Exposes:** nothing.
- **Depends:** none.
- **Choice:** use `py -3.14 -m venv .venv`. Fall back to Python 3.12 if
  pyreadstat has no 3.14 wheel, because the brief rules out compiling.
- **Done when:** `python -c "import pyreadstat, pandas, openpyxl, streamlit, yaml, pytest; print('ok')"` prints `ok`.

### Step 1: Load the data and months
- **Goal:** read the `.sav` in numeric codes with don't-know preserved, plus the month helpers.
- **Files:** `src/data.py`, `tests/test_data.py`.
- **Exposes:**
  ```python
  Month = int  # YYYYMM
  def find_data_file(data_dir: Path) -> Path                       # newest *.sav (A3)
  def load_sav(path: Path) -> tuple[pd.DataFrame, "pyreadstat.metadata_container"]  # apply_value_formats=False, user_missing=True
  def available_months(df: pd.DataFrame) -> list[Month]
  def parse_month(text: str) -> Month                              # "2026-10" | "202610"
  def shift_month(m: Month, k: int) -> Month
  def month_long(m: Month) -> str                                  # "October 2026"
  def month_short(m: Month) -> str                                 # "Oct-26"
  ```
- **Depends:** 0.
- **Done when:** `python -m pytest tests/test_data.py -q` passes. The tests
  assert:
  - months run 202507…202610 (16 months);
  - total rows = 7240;
  - October has 490 rows;
  - `(df.nps_rec == 99).any()`;
  - `shift_month(202601, -1) == 202512`;
  - `month_short(202610) == "Oct-26"`.

### Step 2: Config and dictionary loaders
- **Goal:** typed access to `bank_codes.yml` and `data_dictionary.csv`.
- **Files:** `src/data.py`, `tests/test_data.py`.
- **Exposes:**
  ```python
  @dataclass(frozen=True)
  class Brand: name: str; codes: tuple[int, ...]; provisional: str | None = None
  @dataclass(frozen=True)
  class BankConfig:
      brands: tuple[Brand, ...]; other_codes: tuple[int, ...]
      def known_codes(self) -> set[int]: ...
  @dataclass(frozen=True)
  class Dictionary: variable_labels: dict[str, str]; codes: dict[str, dict[int, str]]
  def load_bank_config(path: Path) -> BankConfig      # raises ValueError if not exactly 5 brands (template rows 5–9)
  def load_dictionary(path: Path) -> Dictionary
  ```
- **Depends:** 1.
- **Done when:** `python -m pytest tests/test_data.py -q` passes, with an added
  test that 5 brands load, `known_codes() == {1,2,3,4,5,97}`, and that
  `Dictionary.codes["main_bank"]` has no 14.

### Step 3: Summary calculations
- **Goal:** spec-correct Summary rows (base, P/Pa/D, NPS, Change, Satisfied), rounding and suppression, all in one module.
- **Files:** `src/calculations.py`, `tests/test_calculations.py`.
- **Exposes:**
  ```python
  SUPPRESS_BELOW: int = 30
  TOTAL_LABEL: str = "Total market"
  @dataclass(frozen=True)
  class NpsResult: base: int; promoters: float; passives: float; detractors: float; nps: float   # unrounded, weighted
  @dataclass(frozen=True)
  class SatResult: base: int; satisfied: float
  @dataclass(frozen=True)
  class SummaryRow:
      label: str; nps: NpsResult; sat: SatResult; prev: NpsResult | None
      def change(self) -> float | None: ...
      def display(self) -> dict[str, int | float | str | None]: ...   # rounded + '*'
  def row_masks(df: pd.DataFrame, config: BankConfig) -> dict[str, pd.Series]   # 5 brands + Total, in report order
  def nps(df: pd.DataFrame) -> NpsResult             # excludes 99
  def satisfied(df: pd.DataFrame) -> SatResult        # excludes 99
  def round1(x: float) -> float                       # half away from zero (A6)
  def show(value: float | None, base: int) -> float | str | None
  def compute_summary(df: pd.DataFrame, config: BankConfig, month: Month) -> tuple[SummaryRow, ...]
  ```
- **Depends:** 2.
- **Done when:** `python -m pytest tests/test_calculations.py -q` passes. The
  tests assert:
  - Corvale Sep-26 display = base 111, P 45.9, Pa 29.4, D 24.7, NPS 21.1;
  - Satisfied 69.7;
  - Total Sep-26 base < 450;
  - tiny synthetic frames: a 99 is excluded from the base, base 29 → `*` and
    base 30 → number, `round1(0.05)==0.1` and `round1(-0.05)==-0.1`, and
    weighting changes P%.

### Step 4: Report object and Summary frame
- **Goal:** the one object both consumers read.
- **Files:** `src/calculations.py`, `tests/test_calculations.py`.
- **Exposes:**
  ```python
  @dataclass(frozen=True)
  class Report:
      data_month: Month
      summary: tuple[SummaryRow, ...]
      def header_label(self) -> str: ...             # "Data month: September 2026"
      def summary_frame(self) -> pd.DataFrame: ...   # index = row labels, columns = A4:H4 headers B..H, display values
  def compute_report(df: pd.DataFrame, config: BankConfig, month: Month) -> Report
  ```
  (Trend fields are added in step 10.)
- **Depends:** 3.
- **Done when:** `python -m pytest tests/test_calculations.py -q` passes, with
  an added assertion that `summary_frame()` columns equal the template headers
  B4:H4 and the index equals A5:A10.

### Step 5: Workbook writer and CLI (Summary end-to-end, vertical slice complete)
- **Goal:** `.sav` → `output/Corvale NPS Tracker - <Mon YYYY>.xlsx` with the Summary sheet filled.
- **Files:** `src/build_report.py`.
- **Exposes:**
  ```python
  def parse_args(argv: list[str] | None) -> argparse.Namespace   # --month, --data, --config, --template, --out
  def output_name(month: Month) -> str                           # "Corvale NPS Tracker - Sep 2026.xlsx"
  def write_workbook(report: Report, template: Path, out_path: Path) -> Path   # writes A2, A5:A9 labels, B5:H10
  def main(argv: list[str] | None = None) -> int
  ```
- **Choice:** load the template with openpyxl and fill cells, rather than build
  a sheet from scratch. Layout and styling come free, and it can't drift from
  the template.
- **Depends:** 4.
- **Done when:**
  `python src/build_report.py --month 2026-09; python -c "import openpyxl; ws=openpyxl.load_workbook('output/Corvale NPS Tracker - Sep 2026.xlsx')['Summary']; print(ws['A2'].value, [c.value for c in ws['B5:H5'][0]])"`
  prints `Data month: September 2026 [111, 45.9, 29.4, 24.7, 21.1, <change>, 69.7]`.

### Step 6: Check framework, dedupe and gating
- **Goal:** checks run before figures, the build stops on FAIL, and a log is always written.
- **Files:** `src/checks.py`, `src/pipeline.py`, `src/build_report.py`, `tests/test_checks.py`.
- **Exposes:**
  ```python
  # checks.py
  class Severity(str, Enum): PASS = "PASS"; FIXED = "FIXED"; WARN = "WARN"; FAIL = "FAIL"
  @dataclass(frozen=True)
  class CheckResult: check_id: str; name: str; severity: Severity; message: str; action: str
  def report_window(month: Month) -> list[Month]                       # month-14 .. month
  def check_data(df, meta, dictionary: Dictionary, config: BankConfig, month: Month,
                 history_dir: Path) -> tuple[pd.DataFrame, list[CheckResult]]
  def check_report(report: Report, df: pd.DataFrame, config: BankConfig) -> list[CheckResult]
  def has_failures(results: list[CheckResult]) -> bool
  def format_log(results: list[CheckResult], *, month: Month, data_file: Path, run_at: datetime) -> str
  # one function per check, uniform shape, e.g.
  def check_exact_duplicates(df: pd.DataFrame, config: BankConfig) -> tuple[pd.DataFrame, CheckResult]
  def check_required_variables(df: pd.DataFrame, dictionary: Dictionary) -> CheckResult
  # pipeline.py
  @dataclass
  class MonthRun:
      month: Month; data_file: Path; checks: list[CheckResult]; report: Report | None; clean_df: pd.DataFrame
      @property
      def failed(self) -> bool: ...
  def run_month(month: Month | None = None, data_path: Path | None = None,
                config_path: Path = ..., dictionary_path: Path = ...,
                history_dir: Path = ...) -> MonthRun   # month None → latest (A18)
  ```
  This step implements C01, C02, C03 and C04. `build_report.main` calls
  `run_month`, then:
  - writes `output/checks_<YYYYMM>.txt`;
  - on FAIL, deletes any stale workbook for that month and returns 1;
  - returns 2 if the file, template or config is missing.
- **Depends:** 5.
- **Done when:**
  `python -m pytest tests/test_checks.py -q; python src/build_report.py --month 2026-10; Select-String -Path output/checks_202610.txt -Pattern "FIXED.*40"`
  shows the C03 line. The pytest run uses synthetic frames for C01–C04.

### Step 7: Code and label checks (October fails here)
- **Goal:** an unannounced brand code fails the build in plain words.
- **Files:** `src/checks.py`, `tests/test_checks.py`.
- **Exposes:** `check_unmapped_bank_codes(df, meta, config, month) -> CheckResult` (C05), `check_label_drift(meta, dictionary) -> list[CheckResult]` (C06).
- **Depends:** 6.
- **Done when:**
  `python src/build_report.py --month 2026-10; "exit=$LASTEXITCODE xlsx=$(Test-Path 'output/Corvale NPS Tracker - Oct 2026.xlsx')"; Select-String output/checks_202610.txt -Pattern "Kestrel Bank"`
  prints `exit=1 xlsx=False` and the C05 line. Also,
  `python src/build_report.py --month 2026-09` still exits 0, because code 14
  is outside September's window (A14).

### Step 8: Value, range, weight and date checks
- **Goal:** catch bad codes and weights in future months.
- **Files:** `src/checks.py`, `tests/test_checks.py`.
- **Exposes:** `check_score_ranges` (C07), `check_other_codes` (C08), `check_weights_valid` (C09), `check_weight_totals` (C10), `check_extreme_weights` (C11), `check_interview_dates` (C12). Each takes `(df, dictionary?, month) -> CheckResult`.
- **Depends:** 7.
- **Done when:** `python -m pytest tests/test_checks.py -q -k "range or weight or date or other_codes"` passes. Each check has one passing and one failing synthetic case.

### Step 9: Coverage and base-plausibility checks
- **Goal:** catch missing months, odd month sizes, vanished brands and don't-know spikes.
- **Files:** `src/checks.py`, `tests/test_checks.py`.
- **Exposes:** `check_month_coverage` (C13), `check_month_sizes` (C14), `check_brand_presence(df, config, month)` (C15, uses `calculations.row_masks`), `check_dont_know_rate` (C17).
- **Depends:** 8.
- **Done when:** `python -m pytest tests/test_checks.py -q -k "coverage or sizes or presence or dont_know"` passes. This includes a test that the real October data, with the current config, yields C15 FAIL for Kestrel Mutual.

### Step 10: Trend calculation
- **Goal:** 13 pooled 3-month NPS periods, pooling respondents and never averaging months.
- **Files:** `src/calculations.py`, `tests/test_calculations.py`.
- **Exposes:**
  ```python
  @dataclass(frozen=True)
  class TrendCell: end_month: Month; months_present: tuple[Month, ...]; result: NpsResult | None
      def display(self) -> float | str | None: ...
  def trend_periods(month: Month, n: int = 13) -> list[Month]
  def compute_trend(df, config, month) -> dict[str, tuple[TrendCell, ...]]
  # Report gains: trend: dict[str, tuple[TrendCell, ...]]; trend_header_label() -> "Periods ending: …";
  #               trend_columns() -> ["3m to Oct-25", …]; trend_frame() -> pd.DataFrame
  ```
- **Depends:** 4.
- **Done when:** `python -m pytest tests/test_calculations.py -q -k trend` passes. The tests assert:
  - Corvale `3m to Sep-26` = 24.2;
  - Sep-26 headers run `3m to Sep-25` … `3m to Sep-26`;
  - a synthetic case where pooled ≠ mean of monthly NPS;
  - an Aug-26 report leaves its first period blank (A8).

### Step 11: Trend sheet output
- **Goal:** the workbook's Trend sheet is filled.
- **Files:** `src/build_report.py`.
- **Exposes:** `write_workbook` now also writes Trend `A2`, `A5:A9`, `B4:N4` and `B5:N10` from `report.trend_frame()`.
- **Depends:** 10, 6.
- **Done when:**
  `python src/build_report.py --month 2026-09; python -c "import openpyxl; ws=openpyxl.load_workbook('output/Corvale NPS Tracker - Sep 2026.xlsx')['Trend']; print(ws['A2'].value, ws['B4'].value, ws['N4'].value, ws['N5'].value)"`
  prints `Periods ending: September 2026 3m to Sep-25 3m to Sep-26 24.2`.

### Step 12: Report-level checks
- **Goal:** the code checks its own arithmetic and the completeness of trend pools.
- **Files:** `src/checks.py`, `tests/test_checks.py`.
- **Exposes:** `check_trend_pool_complete(df, config, month) -> CheckResult` (C16), `check_arithmetic(report, df) -> CheckResult` (C18). Both are called from `check_report`, which `run_month` calls after `compute_report`.
- **Depends:** 10, 9.
- **Done when:** `python -m pytest tests/test_checks.py -q -k "pool or arithmetic"` passes. This includes:
  - a hand-corrupted `Report` (P+Pa+D = 101) → C18 FAIL;
  - real October data with the current config → C16 FAIL for Kestrel.

### Step 13: History fingerprint (prior months moving)
- **Goal:** detect history being rewritten between deliveries.
- **Files:** `src/checks.py`, `src/build_report.py`, `tests/test_checks.py`.
- **Exposes:**
  ```python
  def fingerprint_months(df: pd.DataFrame) -> dict[Month, dict]          # rows, weight_sum, sha256 of canonical rows
  def write_snapshot(df: pd.DataFrame, history_dir: Path) -> Path        # output/history/<latest wave_month>.json
  def load_baseline(history_dir: Path, delivery_month: Month) -> dict | None   # newest snapshot older than this delivery
  def check_history_moved(df, history_dir) -> CheckResult                # C19
  ```
  `build_report.main` calls `write_snapshot` only after a successful workbook
  save. The app never writes.
- **Depends:** 6.
- **Done when:** `python -m pytest tests/test_checks.py -q -k history` passes. The tests:
  - use a tmp dir;
  - snapshot A, then a frame with one changed answer in a past month → WARN naming that month;
  - with no snapshot → WARN "no earlier delivery".

### Step 14: Kestrel resolution (October builds)
- **Goal:** execute section 5 and produce the shippable October artefacts.
- **Files:** `src/checks.py` (C20 `check_provisional_mapping(config) -> CheckResult`), `config/bank_codes.yml` (edited by hand), `output/checks_202610_run1_before_kestrel_decision.txt`, `output/checks_202610.txt`, `output/Corvale NPS Tracker - Oct 2026.xlsx`, `output/history/202610.json`.
- **Depends:** 7–13.
- **Done when:**
  `python src/build_report.py --month 2026-10; python -c "import openpyxl; ws=openpyxl.load_workbook('output/Corvale NPS Tracker - Oct 2026.xlsx')['Summary']; print([c.value for c in ws['A8:H8'][0]])"`
  exits 0 and prints a Kestrel row with numbers (no `*`). The log shows C03
  FIXED and C20 WARN.

### Step 15: Streamlit app
- **Goal:** one page with a month selector, checks at the top, and the Summary figures, or the failure in their place.
- **Files:** `src/app.py`.
- **Exposes:**
  ```python
  @st.cache_data
  def cached_run(month: Month) -> MonthRun   # wraps pipeline.run_month
  def main() -> None
  ```
  The selector lists `data.available_months` (latest first). There is a checks
  table (severity, message, action). If `run.failed`, `st.error` shows each
  FAIL message and no figures. Otherwise
  `st.dataframe(run.report.summary_frame())` plus `report.header_label()`. No
  download, upload, auth or styling.
- **Depends:** 14.
- **Done when:** `streamlit run src/app.py --server.headless true` starts, and
  selecting Oct 2026 shows the same `B5:H10` values as the workbook. Also
  `python -c "import app"` imports cleanly, so there is no work at import time
  outside `main()`. To demonstrate the failure path, temporarily revert the
  Kestrel line and the page shows C05 in place of the figures.

### Step 16: September verification (evidence for "can we trust September?")
- **Goal:** rebuild September from the `.sav` and diff it cell by cell against the shipped file.
- **Files:** `src/diff_workbook.py`, `output/Corvale NPS Tracker - Sep 2026 (rebuilt).xlsx`, `output/sep_2026_diff.txt`.
- **Exposes:**
  ```python
  @dataclass(frozen=True)
  class CellDiff: sheet: str; cell: str; row_label: str; column_label: str; shipped: object; rebuilt: object
  def read_block(path: Path, sheet: str, cell_range: str) -> dict[str, object]
  def diff_workbooks(shipped: Path, rebuilt: Path) -> list[CellDiff]   # Summary B5:H10, Trend B4:N10
  def main(argv: list[str] | None = None) -> int
  ```
  It compares values only and calculates nothing.
- **Depends:** 11.
- **Done when:**
  `python src/build_report.py --month 2026-09 --out output/sep_rebuild; python src/diff_workbook.py "inputs/Corvale NPS Tracker - Sep 2026 (sent to client).xlsx" "output/sep_rebuild/Corvale NPS Tracker - Sep 2026.xlsx" | Tee-Object output/sep_2026_diff.txt`
  lists differences in Summary B–G and Trend B5:N10, none in column H
  (Satisfied %), and Corvale F5 at 13.3 → 21.1. The Trend diff shows how many
  past periods were affected, and that feeds the reply.

### Step 17: Full regression
- **Goal:** prove the repo is green before writing.
- **Files:** none new.
- **Depends:** 16.
- **Done when:** `python -m pytest -q; python src/build_report.py --month 2026-10; $LASTEXITCODE` → all tests pass, `0`.

### Step 18: Writing
Each document is its own commit.
- **18a Technical note:** `writing/technical_note.md`, one page (≤ ~550 words).
  - Leads with finding 3: the September method error, its evidence (the step 16
    diff), and the fact that 13.3 → 4.8 compares two wrong figures.
  - Then the duplicates (C03 evidence: 490 rows, 40 IDs, 14–15 Oct, weight sum
    489.67).
  - Then Kestrel (code 14, 4 → 0, C05/C15/C16), and the Trend sheet masking the
    problem (finding 4).
  - Then what was changed, the assumptions (link to assumptions.md), and what
    to do next.
  - **Done when:** `(Get-Content writing/technical_note.md -Raw -split '\s+').Count` is ≤ 550.
- **18b Reply to Sam:** `writing/reply_to_sam.md`, ≤ 300 words, plain language.
  - The fall isn't real as stated. September's figure was understated, the
    corrected September figure is 21.1, and October's corrected figure comes
    from step 14.
  - The Kestrel stars come from the rebrand code change. We've joined the
    series provisionally, and need his yes/no and the row name.
  - September should be reissued, and earlier months were likely affected too
    (from the step 16 Trend diff).
  - What to say on Thursday.
  - **Done when:** the same word count is ≤ 300.
- **18c README:** `README.md` with:
  - setup;
  - the build command and exit codes (0/1/2);
  - the app command;
  - an outputs list and which files ship;
  - the Kestrel workflow pointer;
  - **"Running unattended" (≤ 10 lines):** Windows Task Scheduler runs a
    watcher when Fieldline's file lands. It runs `build_report.py` for the
    latest month. Exit 1 → email the check log to the team, and nothing goes to
    the client. Exit 0 → the workbook goes to a review folder for analyst
    sign-off. `output/history/` is kept between runs. Config changes go through
    reviewed commits;
  - **"AI tools used":** Claude Code, for reading the pack, planning, drafting
    code and tests and drafting prose. Every figure was verified against the
    `.sav`, and I can explain each line;
  - "Did not get to".
  - **Done when:** `Select-String README.md -Pattern "AI tools used","Running unattended","Did not get to"` returns all three.

### Step 19: Close-out
- **Goal:** keep the logs honest.
- **Files:**
  - `writing/assumptions.md`: fill in "Did not get to" (candidates: Satisfied
    base not shown; Kestrel not confirmed; no backfilled history baseline;
    Excel formatting untouched; no CI).
  - `CLAUDE.md`: layout gains `pipeline.py` and `diff_workbook.py`.
  - `docs/PLAN.md`: tick off completed steps.
- **Depends:** 18.
- **Done when:** `python -m pytest -q` passes and `git status` shows a clean tree after the final commit.

---

## 7. Time box and cut line

The brief caps build time at 60 minutes. Steps 0–7, 10, 11, 14, 15 and 16 are
the core (about 45 min). If time runs out, cut in this order and list the cuts
under "Did not get to":
1. Step 13 (history fingerprint)
2. C11 and C12 from step 8
3. C17 from step 9
4. The pytest coverage for the WARN-only checks

The writing (step 18) is never cut.

## 8. What ships

- `src/`, `config/bank_codes.yml`, `tests/`, `README.md`, `docs/PLAN.md`.
- `output/Corvale NPS Tracker - Oct 2026.xlsx`.
- `output/checks_202610.txt`.
- `output/checks_202610_run1_before_kestrel_decision.txt`.
- `output/history/202610.json`.
- `output/sep_2026_diff.txt` and the rebuilt September workbook.
- `writing/reply_to_sam.md`, `writing/technical_note.md`, `writing/assumptions.md`.
