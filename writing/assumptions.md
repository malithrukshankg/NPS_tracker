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
| 14, 15 | The weight and plausibility thresholds are my judgement, not anything the spec supplies. | What weighting caps do you use, is 450 interviews a month a fixed target, and what month-to-month swing in bank counts is normal? | Weights must total the interview count within 1%, individual weights sit between 0.2 and 5, monthly counts within 5% of the median. Named constants, easy to retune. |
| 6 | 99 is declared user-missing in SPSS. Read with pyreadstat's default it becomes a blank, which is indistinguishable from a genuinely missing answer. | Can a blank ever appear at Q2 or Q3, and what would it mean? | Read with `user_missing=True` so 99 stays visible. A true blank is treated as a data error (C07, FAIL), not as a don't-know. |
| 3 | Next month's delivery will be named `...Nov26.sav`, so the filename is a moving dependency. | Is the file name pattern stable from month to month? | The newest `.sav` in `data/` is used, so no change is needed next month. |

**For RFI**

| # | The issue | What I would ask | What I assumed meanwhile |
|---|---|---|---|
| 1 | The spec defines Base as an unweighted count but states percentages are weighted, so "a share of the base" has two readings. | Confirm that weighted percentages are a share of the summed weights of the people in the base. | Share of summed weights. The only reading where Promoters, Passives and Detractors total 100, which the September workbook confirms. |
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

## Kestrel

4. **Reporting Kestrel through the rebrand is the account team's call.**
   Kestrel Mutual began trading as Kestrel Bank on 1 October, and the supplier
   gave it a new code. Treating that as the same brand continuing, rather than
   a new one starting, changes what the client sees in every past month, so it
   is a client-facing decision and the code does not make it. A code the
   configuration does not recognise stops the build until someone says what it
   is.
   *Would ask Sam:* one unbroken series, or a new row from October? And should
   the row still be headed "Kestrel Mutual"?

19. **Kestrel recorded provisionally so October can be built.** Sam was not
    available, so I recorded the answer I would recommend — the two codes are
    the same brand, reported as one continuous series — on the basis of the
    supplier's note about the name change. It is marked as provisional, so
    every run warns that it is still waiting for sign-off, and the warning
    only stops once someone confirms it. The row keeps the name the spec
    gives it. The failing run from before the decision is kept as evidence of
    what the checks caught. A second warning, that the new code is missing
    from the data dictionary, is left standing: the dictionary is RFI's
    document and not mine to edit.
