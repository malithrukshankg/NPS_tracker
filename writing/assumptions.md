# Assumptions and questions

Appended as decisions are made. Format: the assumption, the reason, and the
question I would have asked in the real job.

## Made

1. **Weighted percentages use the summed weights of respondents in the base,
   not the printed base count.** `inputs/report_spec.md` defines Base as an
   unweighted count but states percentages are weighted; "as a share of the
   base" is therefore read as a share of summed weights. Only reading where
   Promoters + Passives + Detractors = 100, which the September workbook
   confirms.
   *Would ask:* confirm the denominator convention.

2. **Satisfied % suppresses on its own base.** Each question has its own
   don't-knows, so the satisfaction base differs from the NPS base. The spec
   prints only the NPS base and does not say which base drives suppression.
   No effect on October's output — checked every bank-month in the file.
   *Would ask:* should the Satisfied base be shown, and suppress independently?

3. **Data file resolved by convention, not hardcoded filename.** Next month's
   delivery will be `...Nov26.sav`.
   *Would ask Fieldline:* is the filename convention stable?

6. **The .sav is read with `user_missing=True`.** 99 ("don't know") is
   declared user-missing in SPSS. pyreadstat's default turns it into NaN:
   on the October file, a default read gives 0 values of 99 and 403 NaN at
   `nps_rec`, and this read gives 403 values of 99 and 0 NaN. Keeping 99
   means a don't-know stays separate from a genuinely blank answer, which is
   a data error.
   *Would ask Fieldline:* can a blank (system-missing) ever appear at Q2/Q3,
   and what would it mean?

7. **`bank_codes.yml` is checked when loaded, and a bad edit stops the run.**
   It must list exactly five brands (the template has five brand rows,
   A5:A9). No code can belong to two rows or to a row and `other_codes`,
   since that would count the same people twice. Codes must be whole
   numbers. The file is edited by hand to record the Kestrel decision, so
   it is checked like any other input. An optional `provisional:` note on a
   brand marks a mapping that is still waiting for sign-off.
   *Would ask:* will the brand set ever change (a sixth competitor added, or
   one dropped)? If so, the template layout has to change too.

## Open — needs an account-team decision

4. **Kestrel rebrand.** Reporting Kestrel as one continuous series through the
   name change is client-facing, not technical.
   *Would ask Sam:* one unbroken series, or a relabelled row from October?
   And should the row heading become "Kestrel Bank"?

## Could not resolve

5. **The October draft that prompted the email is not in the pack**, so it
   cannot be diffed. Only the correct October figures can be stated, not where
   the manual draft went wrong.

## Did not get to

(fill in before sending)
