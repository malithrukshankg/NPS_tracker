# Take-home task: Corvale Bank Brand NPS Tracker

Thank you for taking the time to do this. Everything in this pack is made up: the bank, the brands, the people
and every respondent.

**Time:** 30 to 60 minutes. Please stop there. We would rather see clear thinking and an honest list of what you
did not get to than a polished result that took an afternoon.

**Afterwards:** a 30-minute conversation where you walk us through what you found and how.

## The situation

Our team runs a monthly survey for Corvale Bank, a fictional retail bank. Each month a fieldwork supplier
sends an SPSS file, and an analyst builds an Excel report by hand, the *Brand NPS Tracker*, which goes to the
client.

We are moving this report to Python so it builds straight from the month's SPSS file. You are picking it up
for the October 2026 run. The October data file has arrived, and the account manager has already seen a
first draft made the old way and is worried about it (see their email).

## What is in the pack

| File | What it is |
|---|---|
| `data/Corvale Consumer Pulse Oct26.sav` | The October 2026 data file. It holds every month from July 2025 to October 2026. |
| `inputs/report_spec.docx` | How each figure in the report is defined (also supplied as `.md`). |
| `inputs/data_dictionary.csv` | The variables and codes we expect in the file. |
| `inputs/Corvale NPS Tracker - TEMPLATE.xlsx` | The empty report layout. |
| `inputs/Corvale NPS Tracker - Sep 2026 (sent to client).xlsx` | Last month's report, built by hand, as the client received it. |
| `inputs/email_from_account_manager.txt` | The email that started this. |
| `inputs/fieldwork_notes_oct26.txt` | The supplier's notes for October. |

## What we would like you to do

1. **Automate the report.** Write Python that reads the SPSS file and produces the October 2026 tracker
   workbook in the template's layout, following the report spec. It should be able to build any month in the
   file, not only October.

2. **Automate the checking.** Add checks that run every month, before anyone looks at the report, so that
   problems with the data or the numbers are caught by the code and not by the client. A failed check should
   say, in plain words, what is wrong and what to do next. Think about what would have caught this month's
   problems, and what might go wrong in a future month. The whole build should run from one command for a
   given month, and that command should stop with an error when a check fails.

3. **Show it in a dashboard.** Build a one-page Streamlit app with a month selector, the Summary figures for
   the chosen month, and the results of your checks at the top of the page. Keep it thin: we are looking at
   how it is put together, not how it looks. The app and the workbook must take their figures from the same
   code, so each calculation lives in one place. When a check fails, the app shows the failure in place of
   the figures.

4. **Investigate.** Work out what is going on with the concerns in the account manager's email, and anything
   else you find along the way. Decide what you can fix yourself and what needs someone else's decision.

5. **Write back.** Two short pieces of writing:
   - A reply to the account manager, 300 words at most. They are not technical and they need to know what to
     tell the client.
   - A technical note for the team, one page at most: what you found, the evidence, what you changed, what
     you assumed, and what you would do next with more time.

## What to send back

A zip or a repository link holding:

- your code, including the Streamlit app, with a short README saying how to run the build and the app
- in the README, ten lines at most on how you would have this run unattended each month
- the October 2026 workbook your code produced
- the output of your checks for October
- the reply to the account manager and the technical note

## Ground rules

- Use any Python libraries you like. `pyreadstat` reads `.sav` files; `openpyxl` writes Excel;
  `streamlit` runs the dashboard.
- You may use whatever tools you normally would, AI assistants included. Tell us what you used and for what.
  In the conversation we will ask you to explain your code and your reasoning.
- If something is unclear, make a sensible assumption, write it down and carry on. In the real job you would
  ask someone; here, the question you would have asked is worth as much as the answer.
- The report does not need to look exactly like the template. Right numbers in the right cells matter more
  than formatting.
