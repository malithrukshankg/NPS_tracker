# Assumptions and questions

Where something was unclear, I made a sensible assumption, wrote it down and
carried on. Each entry gives the assumption, why I made it, and the question I
would have asked in the real job.

Entries are numbered in the order they were logged. The code refers to them by
number (for example `assumptions #12`), so the numbers stay fixed even though
the entries below are grouped by topic.

## Questions waiting on an answer

The short list. Each is a decision I could not make on my own, so the build
carries a working assumption and keeps running. Everything else below was
decided and can be revisited.

**For the account team (Sam)**

| # | The issue | What I would ask | What I assumed meanwhile |
|---|---|---|---|
| 4, 19 | Kestrel Mutual began trading as Kestrel Bank on 1 October and the supplier issued it a new code, so the brand can be read as one continuing series or as a new entity. | Should Kestrel be reported as one unbroken series through the rename, and should the row now be headed "Kestrel Bank"? | One continuous series, heading left as "Kestrel Mutual". Recorded in `bank_codes.yml` as provisional, and C20 warns on every run until it is confirmed. |
| 10 | The client holds a September NPS of 13.3. October is compared against the spec-correct 21.1, so the change figure will not match the two numbers they already have. | Until a corrected September goes out, should October's change figure carry a note saying September was restated? | No note added. October compares against the recalculated September, and the discrepancy is raised in the reply to Sam instead. |
| 21 | The don't-know error is systematic, not a slip, so it probably runs back beyond September — but only the September workbook is in the pack, so nothing earlier can be tested. | Can we have the earlier monthly reports as sent to the client? | Only September is stated as wrong. Earlier months are described as likely affected, not confirmed. Each can be checked the same way in minutes. |
| 2 | NPS and Satisfied % are built on different groups, because each question has its own don't-knows. The template prints one base, and it is the NPS base. | Should the Satisfied % base be shown as its own column? | Not shown — the template has no column for it. Satisfied % is still suppressed on its own base. No month in this file diverges. |
| 16 | The data starts in July 2025, so any report month before September 2026 has trend periods that cannot be filled. | Blank those cells with a note, or publish a shorter trend with fewer columns? | Left blank. Blank reads as "no data exists"; `*` would wrongly imply "too few people to publish". Affects report months before September 2026 only. |

**For Fieldline (the data supplier)**

| # | The issue | What I would ask | What I assumed meanwhile |
|---|---|---|---|
| 13 | 40 October interviews appear twice, identical in every column, dated 14–15 October — matching the note about the re-sent upload. | Are these the re-sent 14–15 October upload rather than genuine re-interviews? | Treated as duplicates and dropped automatically, reported as FIXED. A repeated ID with *different* answers would instead fail the build. |
| 18 | Each delivery re-sends every month, so history can change between deliveries without anyone noticing. There is no September `.sav` in the pack. | Can you re-send the September delivery, so October's earlier months can be checked against it? | October's run has nothing to compare with and says so. This build saves the fingerprint the next delivery will be checked against. |
| 14, 15 | The weight and plausibility thresholds are my judgement, not anything the spec supplies. | What weighting caps do you use, is 450 interviews a month a fixed target, and what month-to-month swing in bank counts is normal? | Weights must total the interview count within 1%, individual weights sit between 0.2 and 5, monthly counts within 5% of the median. Named constants, easy to retune. |
| 6 | 99 is declared user-missing in SPSS. Read with pyreadstat's default it becomes a blank, which is indistinguishable from a genuinely missing answer. | Can a blank ever appear at Q2 or Q3, and what would it mean? | Read with `user_missing=True` so 99 stays visible. A true blank is treated as a data error (C07, FAIL), not as a don't-know. |
| 3 | Next month's delivery will be named `...Nov26.sav`, so the filename is a moving dependency. | Is the file name pattern stable from month to month? | The newest `.sav` in `data/` is used, so no change is needed next month. |

**For RFI**

| # | The issue | What I would ask | What I assumed meanwhile |
|---|---|---|---|
| 1 | The spec defines Base as an unweighted count but states percentages are weighted, so "a share of the base" has two readings. | Confirm that weighted percentages are a share of the summed weights of the people in the base. | Share of summed weights. The only reading where Promoters, Passives and Detractors total 100, which the September workbook confirms. |
| 8 | Rounding at the end means a printed NPS can differ by 0.1 from printed Promoters minus printed Detractors, so a client checking the arithmetic finds it off. | Should printed NPS always equal printed Promoters minus printed Detractors exactly? | Calculated from unrounded percentages and rounded once at the end, which is more accurate but not always internally consistent. |
| 7 | The template has exactly five brand rows, so the reported brand set is baked into the layout. | Will the set of reported brands ever change — a sixth competitor added, or one dropped? | `bank_codes.yml` must list exactly five brands, and a bad edit stops the run. A change to the brand set means a change to the template. |
| 17 | A brand with respondents in two of a period's three months pools a base over 30 and prints a normal-looking figure built from incomplete data. | If a small brand ever genuinely has an empty month, should its trend cell be blank or starred? | Partial periods fail the build (C16) rather than print. No brand in this file comes close — the smallest month is 31. |

## How the figures are calculated

1. **Weighted percentages use the summed weights of respondents in the base,
   not the printed base count.** `inputs/report_spec.md` defines Base as an
   unweighted count but states percentages are weighted; "as a share of the
   base" is therefore read as a share of summed weights. It's the only reading
   where Promoters + Passives + Detractors = 100, which the September workbook
   confirms.
   *Would ask:* confirm the denominator convention.

2. **Satisfied % suppresses on its own base.** Each question has its own
   don't-knows, so the satisfaction base differs from the NPS base. The spec
   prints only the NPS base and does not say which base drives suppression.
   No effect on October's output: checked every bank-month in the file.
   *Would ask:* should the Satisfied base be shown, and suppress independently?

8. **Rounding: half away from zero, to 1 dp, only on the printed figure.**
   NPS and Change are calculated from unrounded percentages, so a printed
   NPS can differ from printed Promoters minus printed Detractors by 0.1.
   Python's `round()` rounds half to even (0.25 → 0.2), which an analyst
   checking in Excel would not expect, so the code rounds the way Excel does.
   *Would ask:* should NPS be Promoters minus Detractors after rounding, so
   the printed columns always subtract exactly?

9. **Total market is every respondent with a valid score, whatever their
   `main_bank` code**, a code missing from `bank_codes.yml` included. The spec
   says "Everyone, including Other". So in October the 51 code-14 people are
   in Total market while dropping out of the Kestrel row. The checks, not the
   calculation, are what stop the build.

10. **Change vs previous month** is `*` if either month's base is under 30,
    and blank if the previous month is not in the file (only July 2025). It
    is always measured against the previous month recalculated from this
    file, so October is compared with the spec-correct 21.1, never with the
    13.3 already published.
    *Would ask:* until September is reissued, should the client-facing change
    figure carry a note that the earlier figure was restated?

16. **Trend: suppression and short history.** Each Trend cell suppresses on
    its pooled 3-month base, the people it is actually calculated from. A
    period whose three months are not all in the file is left blank rather
    than calculated from fewer months. The file starts in July 2025, so a full
    13-period trend exists only for report months September and October 2026.
    Earlier months still build, with blank leading cells.
    *Would ask:* should a blank period carry a note, or would the client
    rather see a shorter trend?

## Reading the data

3. **The data file is found by convention, not a hard-coded name.** The
   newest `.sav` in `data/` is used, so next month's `...Nov26.sav` needs no
   change.
   *Would ask Fieldline:* is the file name pattern stable?

6. **The .sav is read with `user_missing=True`.** 99 ("don't know") is
   declared user-missing in SPSS. pyreadstat's default turns it into a blank:
   on the October file, a default read gives 0 values of 99 and 403 blanks at
   `nps_rec`, and this read gives 403 values of 99 and 0 blanks. Keeping 99
   means a don't-know stays separate from a genuinely blank answer, which is
   a data error.
   *Would ask Fieldline:* can a blank ever appear at Q2/Q3, and what would it
   mean?

7. **`bank_codes.yml` is checked when loaded, and a bad edit stops the run.**
   It must list exactly five brands (the template has five brand rows,
   A5:A9). No code can belong to two rows or to a row and `other_codes`,
   since that would count the same people twice. Codes must be whole
   numbers. The file is edited by hand to record the Kestrel decision, so
   it is checked like any other input. An optional `provisional:` note on a
   brand marks a mapping that is still waiting for sign-off.
   *Would ask:* will the brand set ever change (a sixth competitor added, or
   one dropped)? If so, the template layout has to change too.

## The checks

12. **Check scope.** A problem inside the months the report reads (the
    report month and the 14 before it, which the 13 trend periods need) is a
    FAIL. The same problem only in older months is a WARN. So September can
    still be rebuilt while October's Kestrel question is open.

13. **Duplicates.** Rows identical in every column are dropped automatically
    (first copy kept) and reported as FIXED, never silently. A `resp_id`
    that repeats with *different* answers fails the build, because there is
    no safe way to choose. Both checks run over the whole file.
    *Would ask Fieldline:* confirm the 40 October repeats are the re-sent
    14–15 Oct upload and not real re-interviews.

14. **Check thresholds are judgement, not given.** Each month's weights
    must add up to its interview count within 1%, and to within 2% of the
    median month. Single weights must sit between 0.2 and 5. They are named
    constants at the top of `src/checks/weights.py`. On this file the real
    weights run 0.28–2.88 and every month adds up to exactly 450.00 once
    duplicates are removed, so nothing fires. Run on the raw file, the
    weight-total check flags October at 489.7, so it would have caught the
    duplicates on its own as well.
    A blank at Q2 or Q3 counts as a data error (C07, FAIL), not a don't know.
    *Would ask Fieldline:* what weighting caps do you use, and is 450
    interviews a month a fixed target?

15. **Plausibility thresholds, also judgement.** They live in
    `src/checks/coverage.py`.
    - A month's interview count may be within 5% of the median month (C14).
    - A bank that had at least 30 respondents last month and none this month
      fails the build (C15). Falling by more than half gives a WARN. These use
      respondent counts (people naming that bank), not the NPS base, because
      the question is whether the people are in the file at all.
    - Q2 "don't know" may move up to 10 points against the previous three
      months pooled, unweighted (C17). On this file it runs 4–8% a month.

    C15 catches Kestrel a second way, separate from C05, so one check
    breaking or being loosened wouldn't hide the problem.
    *Would ask Fieldline:* what month-to-month swing in bank counts is normal
    for this sample design?

17. **Partial trend periods fail the build (C16).** If a brand has
    respondents in some of a period's three months but none in another, the
    build stops, even though the pooled base is over 30 and nothing would be
    starred. In October, Kestrel's `3m to Oct-26` would print -0.6 on a base
    of 98, built from August and September only. C16 reads only the input
    data, so it runs with the data checks rather than after the report is
    calculated. That way it shows up in October's log alongside C05 and C15.
    The cost: a genuinely small bank with an empty month would also fail. No
    brand here has come near that (smallest month: 31).
    C18 checks the report's own arithmetic after calculation. If it fails,
    the figures are withheld like any other FAIL.
    *Would ask:* if a small brand ever genuinely has an empty month, should
    its trend cell be blank or starred?

18. **Past months changing between deliveries (C19, WARN).** Each delivery
    re-sends every month. After a good build, a fingerprint of every month
    (rows, weight sum, a hash of the rows) is saved to
    `output/history/<delivery month>.json`. The next delivery is compared with
    the newest earlier one. A changed past month is a WARN, not a FAIL: the
    new data may be the correction, but figures already sent would move, and
    the account team should hear that from us first. The fingerprint is
    saved only when the delivery's own latest month builds. Rebuilding
    September from the October file doesn't sign October off. There is no
    September `.sav` in the pack, so October's run has nothing to compare
    with and says so.
    *Would ask Fieldline:* can we have the September delivery, so October's
    history can be checked rather than taken on trust?

## Kestrel

4. **Reporting Kestrel through the rebrand is the account team's call.**
   Whether Kestrel is one continuous series through the name change is a
   client-facing decision, not a technical one, so the code doesn't make it.
   An unknown code fails the build until `config/bank_codes.yml` says what
   it is.
   *Would ask Sam:* one unbroken series, or a relabelled row from October?
   And should the row heading become "Kestrel Bank"?

19. **Kestrel recorded provisionally so October can be built.** Sam isn't
    available, so I recorded the decision I'd recommend: code 14 "Kestrel
    Bank" is joined to the Kestrel Mutual row as one continuous series. The
    basis is Fieldline's note that Kestrel Mutual began trading as Kestrel
    Bank on 1 October. It sits in `config/bank_codes.yml` with a
    `provisional:` note, and C20 warns on every run until someone deletes
    that line. The row keeps the spec's label "Kestrel Mutual". The failing
    run before the decision is kept as evidence:
    `output/checks_202610_run1_before_kestrel_decision.txt`. C06 still warns
    that code 14 isn't in the data dictionary. That's correct, because the
    dictionary is RFI's file and I haven't edited it.

## The build and the app

11. **Output and defaults.** The workbook is named
    `Corvale NPS Tracker - Oct 2026.xlsx`, matching the September file. With
    no `--month`, the build uses the latest month in the file, so it can run
    unattended. The template is filled in place, not rebuilt, so the layout
    and footer can't drift from it. Row labels in A5:A10 are written from
    `bank_codes.yml`, so a renamed row needs no code change.

20. **The app is read-only and never serves stale results.** It calls
    the same `run_month` as the build, and never writes a workbook, log or
    history snapshot. Results are cached, but the cache key includes the
    modified time of the `.sav`, `bank_codes.yml` and the dictionary, so
    recording the Kestrel decision shows up straight away. Streamlit's usage
    statistics are turned off in `.streamlit/config.toml`, because an
    internal tool on a client server shouldn't send telemetry anywhere.

22. **Check descriptions open on click, not on hover.** Clicking a row in the
    app's checks table shows what that check looks for, why it matters, and
    its scope (whole file, report months, or selected month). Streamlit's
    table can't show a tooltip on a row, so it's click. The descriptions sit
    in `src/checks/descriptions.py`, next to the checks, and a test fails if a
    check has none. The scope line is there because most checks read the
    whole file, so the checks table looks the same whatever month is picked.
    The check log prints the same description above each result, so someone
    reading the log alone knows what each check is for.

## Could not resolve from the pack

5. **The October draft that prompted the email is not in the pack**, so it
   cannot be diffed cell by cell. *Partly resolved:* the old hand-build
   method, with don't-know counted as a detractor and run on the raw file
   with the 40 duplicates still in, gives Corvale October exactly 4.8, the
   figure in Sam's email. The same method gives September 13.3, the
   published figure. So the draft is explained by both defects together.
   Only Corvale's figure is quoted in the email, so the other rows can't be
   confirmed.

21. **How far back the don't-know error goes.** Only the September workbook
    is in the pack. Its Trend sheet is wrong in all 78 cells, going back to
    "3m to Sep-25", so the hand build used the same method throughout that
    workbook. Whether earlier monthly reports went to the client with the
    same error can't be checked from here.
    *Would ask the account team:* can we have the earlier reports as sent,
    to diff them the same way (`src/diff_workbook.py`)?

## Did not get to

Each item says what's missing, and what would close it. A shorter version is
in `docs/PROJECT.md`.

- **Kestrel confirmation.** It's mapped provisionally (#19). Closes when Sam
  answers and someone deletes the `provisional:` line, or renames the row.
- **A history baseline before October.** There's no September `.sav`, so C19
  can only say "nothing to compare with" (#18). Closes when Fieldline
  re-sends September and it's run first.
- **Diffs of earlier sent reports.** Only September's is in the pack (#21).
  `src/diff_workbook.py` is ready for the others.
- **Showing the Satisfied % base.** It suppresses on its own base (#2), but
  the template has no column for it.
- **Updating the data dictionary for code 14.** It's RFI's file, so C06
  keeps warning until its owner adds the code.
- **Validating check thresholds with Fieldline** (#14, #15).
- **Excel number formats.** Values are right, but 24.0 displays as 24.
- **CI, a real scheduler and email alerting.** Only the README's plan exists.
- **A Trend view in the app.** The brief asks for Summary only.
