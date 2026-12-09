# Test with your own .sav file

Back to the [README](../README.md).

You can run the build and the app on a `.sav` of your own, for example one
with a bank code that isn't in the config. Nothing in the code or config needs
to change.

## What the file needs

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

## Steps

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
[exit codes](USAGE.md#build-the-workbook)). `output/try/checks_YYYYMM.txt`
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

## What to expect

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
[the Kestrel example](USAGE.md#when-a-check-fails-the-kestrel-example). Then
rebuild with `--config path/to/your_copy.yml`.
