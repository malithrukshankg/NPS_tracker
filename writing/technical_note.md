# Corvale Brand NPS Tracker, October 2026: technical note

## Summary

We found three problems. Two of them explain the fall Sam asked about. The
third explains the empty Kestrel row.

| | Problem | What it affected | Where it stands |
|---|---|---|---|
| 1 | "Don't know" answers were counted as unhappy customers | Every report sent to the client, not just October. All NPS figures too low, and two brands shown falling when they rose. | Fixed. September should be reissued. |
| 2 | 40 interviews were delivered twice | October only. Pushed Corvale's score down further. | Fixed automatically, and reported on every run. |
| 3 | Kestrel's rebrand moved its customers to a new code | October only. Kestrel's row showed stars, and the trend sheet would have printed a wrong figure without warning. | The build stops until someone decides. Recorded provisionally. |

Problems 1 and 2 together turn Corvale's real figures of 21.1 in September and
18.8 in October into the 13.3 and 4.8 Sam was looking at.

---

## 1. "Don't know" answers were counted as detractors

**What I found.** The spec says a Q2 "don't know" is left out of the base and
out of every NPS figure. The hand-built report instead counted those people as
detractors and kept them in the base. Every NPS the client has received is too
low, and this is not specific to October.

**Evidence.** Calculating September the old way reproduces the published
figures exactly — Corvale base 120, NPS 13.3 — which identifies the method
beyond doubt. Per the spec it is base 111, NPS 21.1. Rebuilding September and
diffing it against the file that was sent ([`output/sep_2026_diff.txt`](../output/sep_2026_diff.txt)): 36 of
42 Summary cells differ, covering every Q2 column in every row; all 78 Trend
cells are too low, by 2.7 to 12.8 points. Satisfied % matches in all six rows,
so the data and weights are sound and only Q2 was mishandled. Direction was
reversed twice: Northgate was shown falling (−0.4) when it rose (+4.9), and
Harbourline falling (−6.2) when it rose (+0.7).

| Corvale | Old method | Correct |
|---|---|---|
| September | 13.3 | 21.1 |
| October | 4.8 | 18.8 |
| Change | −8.5 | −2.3 |

The fall Sam asked about is 8.5 points. Almost all of it came from this
problem and from the duplicates, not from Corvale. The real fall is 2.3
points, which is too small to mean anything: over the past year Corvale's
score has moved by as much as 11.5 points from one month to the next, with
111 to 145 people answering each month. The 3-month figure, which exists to
smooth that out, moves from 24.2 to 21.6.

**What I changed.** Don't-knows are excluded from the base and from every NPS
figure, in one shared calculation used by both the workbook and the app.
Satisfied % drops its own don't-knows separately, since the two questions have
different ones.

**What I assumed.** October's change is measured against September
recalculated (21.1), not the published 13.3.

**What I would do next.** Reissue September, once the account team decides.
Earlier reports can be checked the same way with
[`src/diff_workbook.py`](../src/diff_workbook.py) —
the error is systematic, so months before September are likely affected too,
but only the September workbook is in the pack, so that is unproven.

## 2. Forty interviews were delivered twice

**What I found.** October contains 40 duplicate interviews, which depress
Corvale's figure further.

**Evidence.** October has 490 rows against exactly 450 in every other month.
The extra 40 are identical in every column and all were interviewed on 14 or
15 October — the upload Fieldline re-sent on the 16th. The weights agree: they
total 489.7 instead of 450. Sixteen of the copies are Corvale customers.

**What I changed.** Exact copies are removed automatically and always reported
([C03](../docs/CHECKS.md#c03-exact_duplicates)). A respondent ID repeating with *different* answers cannot be resolved
safely, so it stops the build instead ([C04](../docs/CHECKS.md#c04-conflicting_ids)).

**What I assumed.** That these are the re-sent upload rather than genuine
re-interviews. Worth confirming with Fieldline.

**What I would do next.** Nothing further; the check covers future months.

## 3. Kestrel's rebrand moved its customers to a new code

**What I found.** Q1 carries a new code, 14 "Kestrel Bank", absent from the
data dictionary. Code 4 falls from 51 respondents in September to none in
October, which is why the row suppressed to asterisks.

**Evidence.** Code 14 holds 49 respondents once duplicates are removed.
Fieldline's notes record that Kestrel Mutual began trading as Kestrel Bank on
1 October. The failing run is kept at
[`output/checks_202610_run1_before_kestrel_decision.txt`](../output/checks_202610_run1_before_kestrel_decision.txt).

**What I changed — catching it.** Three checks stop the build, each reading a
different signal, so loosening or breaking one would not let this through.

- [C05](../docs/CHECKS.md#c05-unmapped_bank_codes) reads the codes: a value
  appears that the brand list does not recognise.
- [C15](../docs/CHECKS.md#c15-brand_presence) reads the counts: a brand with a
  usable base last month has lost all of its respondents.
- [C16](../docs/CHECKS.md#c16-trend_pool_complete) reads the trend pools: a
  3-month period has respondents from only some of its three months.

[C16](../docs/CHECKS.md#c16-trend_pool_complete) is the one that matters most,
because it is the only one guarding a figure that would otherwise look
perfectly normal. On the Summary sheet the problem is loud: Kestrel's base
falls to zero, the suppression rule fires, and the row prints asterisks —
which is exactly what Sam noticed. On the Trend sheet it would have been
silent. The three months to October pool August (52), September (51) and
October (0), giving a base of 98. That is far above the 30 threshold, so no
asterisk appears, and the cell would have printed −0.6 — a two-month figure
presented as a three-month one. A wrong number that looks right is worse than
a blank, because nothing prompts anyone to ask about it.

**What I changed — joining the two names.** Both codes now map to a single
row in `config/bank_codes.yml`:

```yaml
- name: Kestrel Mutual
  codes: [4, 14]
```

Everything follows from that one line. Respondents answering 4 (to September)
and 14 (from October) are pooled into the same brand row, so the monthly
series and the 3-month trend run unbroken across the rename — no gap, no
second Kestrel row, and the twelve months of history stay comparable. The row
keeps the label the spec gives it, "Kestrel Mutual", because renaming a
client-facing row is the account team's call.

The mapping file is validated when it loads, like any other input: it must
list exactly five brands, matching the five brand rows in the template, and no
code may appear in two rows or in both a row and `other_codes`, which would
count the same people twice.

Total market needed no change. It is defined as every respondent with a valid
score whatever their code, so the 51 code-14 people were always inside it —
which is why the market total moved far less than the Kestrel row did while
the problem was live.

**What I assumed.** Recorded provisionally as one continuous series, the
decision I would recommend. [C20](../docs/CHECKS.md#c20-provisional_mapping) warns on every run until someone confirms it.
On that basis Kestrel is base 44, NPS 7.8 in October. Whether to report the
brand unbroken, and whether the row should be renamed, is the account team's
call, not the code's.

**What I would do next.** Get Sam's answer, then remove the provisional note.

---

## What was built

One command builds a month (`src/build_report.py --month YYYY-MM`); any failed
check exits 1 and writes no workbook. Twenty checks run before any figure is
calculated, each saying what is wrong and what to do about it. All twenty are listed in
[docs/CHECKS.md](../docs/CHECKS.md). Every figure
comes from one place (`pipeline.run_month`), used by both the workbook and the
Streamlit app, which shows failures in place of figures. Each successful build
saves a fingerprint of every month, so the next delivery is warned if history
changes ([C19](../docs/CHECKS.md#c19-history_moved)). 123 tests, including September's correct figures and a check
that the app and the workbook agree.

## Other assumptions

[writing/assumptions.md](assumptions.md) holds the full list — 12 open
questions, each with the assumption used meanwhile. The ones that affect figures: rounding is half
away from zero and applied to the printed figure only; Trend cells suppress on
the pooled base; the check thresholds are my judgement, not supplied.

## What I would do next, with more time

**For the client**

- Reissue September once the account team decides, and work back through
  earlier months as their workbooks become available
  ([`src/diff_workbook.py`](../src/diff_workbook.py) checks each one in
  minutes).
- Show the Satisfied % base. It can differ from the NPS base, and today only
  the NPS base is printed, so one figure in each row is built on a number the
  client cannot see. It needs a template change, so it is the account team's
  call.
- Make the printed figures reconcile. NPS is calculated from unrounded
  percentages, so a printed NPS can differ by 0.1 from printed Promoters minus
  printed Detractors. More accurate, but a client checking the arithmetic
  finds it off. I would compute from the rounded figures instead and record
  the lost precision as the trade-off.

**For the data**

- Get the September delivery from Fieldline, so October's history is verified
  rather than taken on trust. Until then
  [C19](../docs/CHECKS.md#c19-history_moved) has no baseline.
- Add a month-on-month movement check: flag any brand moving more than a set
  number of points for a human to look at before the report goes out. That
  would have raised Corvale's apparent 8.5-point fall automatically, rather
  than relying on the account director to notice. Setting the threshold needs
  the research team's view on normal volatility.
- Report whether a change is statistically meaningful. On bases of 110 to 145
  a swing of several points is often noise, and the report currently gives the
  client no way to tell signal from sampling. Confidence intervals, or a
  simple significance flag on the change column, would.

**For the pipeline**

- Set it up to run unattended each month, as described in the
  [README](../README.md): scheduled run, archived delivery, and an email to
  the reporting team whether it passes or fails.
- Generate [docs/CHECKS.md](../docs/CHECKS.md) from
  `src/checks/descriptions.py` rather than maintaining both. The same
  single-source principle the figures already follow.
- Parameterise the brand rows. The template has five fixed brand rows, so
  adding a sixth competitor today means changing the template and the config
  together. Worth doing before it is needed rather than during a wave.
