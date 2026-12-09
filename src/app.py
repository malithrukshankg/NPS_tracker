"""One-page dashboard: month selector, checks at the top, Summary figures.

    streamlit run src/app.py

Thin by design: checks and figures come from pipeline.run_month, the same
call build_report.py makes, so the page and the workbook can't disagree.
When a check fails, the failures are shown in place of the figures. The app
only reads; it never writes a workbook, log or history snapshot.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

import checks
import data
import pipeline
from data import Month


def _inputs_stamp() -> tuple:
    """Changes whenever an input file changes, so the cache never serves a
    stale result (e.g. right after the Kestrel decision is recorded)."""
    data_file = data.find_data_file(pipeline.DEFAULT_DATA_DIR)
    files = (data_file, pipeline.DEFAULT_CONFIG, pipeline.DEFAULT_DICTIONARY)
    return tuple((str(p), Path(p).stat().st_mtime) for p in files)


@st.cache_data(show_spinner=False)
def cached_months(stamp: tuple) -> list[Month]:
    df, _ = data.load_sav(Path(stamp[0][0]))
    return data.available_months(df)


@st.cache_data(show_spinner="Running checks...")
def cached_run(month: Month, stamp: tuple) -> pipeline.MonthRun:
    # Paths read at call time (not as defaults), so tests can point them elsewhere.
    return pipeline.run_month(
        month,
        Path(stamp[0][0]),
        config_path=pipeline.DEFAULT_CONFIG,
        dictionary_path=pipeline.DEFAULT_DICTIONARY,
        history_dir=pipeline.DEFAULT_HISTORY,
    )


def checks_table(results: list[checks.CheckResult]) -> pd.DataFrame:
    return pd.DataFrame(
        [(r.severity.value, f"{r.check_id} {r.name}", r.message,
          r.action if r.severity is not checks.Severity.PASS else "")
         for r in results],
        columns=["Result", "Check", "What we found", "What to do"],
    )


def show_description(result: checks.CheckResult) -> None:
    d = checks.describe(result.check_id)
    if d is None:
        st.info(f"**{result.check_id} {result.name}**: no description recorded.")
        return
    st.info(f"**{result.check_id} {result.name}**\n\n"
            f"**Looks for:** {d.looks_for}\n\n"
            f"**Why it matters:** {d.why}\n\n"
            f"**Scope:** {d.scope}")


def main() -> None:
    st.set_page_config(page_title="Corvale Brand NPS Tracker")
    st.title("Corvale Bank - Brand NPS Tracker")

    try:
        stamp = _inputs_stamp()
        months = cached_months(stamp)
    except (FileNotFoundError, ValueError) as e:
        st.error(f"Can't load the data: {e}")
        return

    month = st.selectbox("Report month", list(reversed(months)), format_func=data.month_long)
    try:
        run = cached_run(month, stamp)
    except (FileNotFoundError, ValueError) as e:
        st.error(f"Can't run the checks: {e}")
        return

    # Checks first, before any figure.
    counts = {s: sum(r.severity is s for r in run.checks) for s in checks.Severity}
    st.subheader(f"Checks for {data.month_long(run.month)}")
    st.caption(f"{run.data_file.name}: " + ", ".join(
        f"{counts[s]} {s.value}" for s in checks.Severity))
    picked = st.dataframe(checks_table(run.checks), hide_index=True, key="checks",
                          on_select="rerun", selection_mode=["single-row", "single-cell"])
    # A click on a cell selects the cell; the checkbox at the row's left edge
    # selects the row. Either one opens the description.
    rows = picked.selection.rows or [cell[0] for cell in picked.selection.cells]
    if rows:
        show_description(run.checks[rows[0]])
    else:
        st.caption("Click a check to see what it looks for.")

    if run.failed:
        st.error("A check failed, so no figures are shown for "
                 f"{data.month_long(run.month)}. The workbook build stops for the same reason.")
        for r in run.checks:
            if r.severity is checks.Severity.FAIL:
                st.error(f"**{r.check_id} {r.name}**: {r.message}\n\n**What to do:** {r.action}")
        return

    st.subheader(run.report.header_label())
    st.dataframe(run.report.summary_frame())
    st.caption("Weighted. Report month only. * = base under 30, not shown.")


if __name__ == "__main__":
    main()
