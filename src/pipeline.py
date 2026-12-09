"""One month, end to end: load -> check -> calculate.

The workbook build and the Streamlit app both call run_month, so they see
the same checks, the same cleaned data and the same figures.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

import calculations
import checks
import data
from data import Month

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = ROOT / "data"
DEFAULT_CONFIG = ROOT / "config" / "bank_codes.yml"
DEFAULT_DICTIONARY = ROOT / "inputs" / "data_dictionary.csv"
DEFAULT_HISTORY = ROOT / "output" / "history"


@dataclass
class MonthRun:
    month: Month
    data_file: Path
    checks: list[checks.CheckResult]
    report: calculations.Report | None  # None when a check failed
    clean_df: pd.DataFrame

    @property
    def failed(self) -> bool:
        return checks.has_failures(self.checks)


def run_month(
    month: Month | None = None,
    data_path: Path | None = None,
    config_path: Path = DEFAULT_CONFIG,
    dictionary_path: Path = DEFAULT_DICTIONARY,
    history_dir: Path = DEFAULT_HISTORY,
) -> MonthRun:
    """Load, check, and (if nothing failed) calculate the report for `month`.

    month None means the latest month in the file. Raises FileNotFoundError
    or ValueError if an input file is missing or unreadable.
    """
    data_path = Path(data_path) if data_path else data.find_data_file(DEFAULT_DATA_DIR)
    for path in (data_path, config_path, dictionary_path):
        if not Path(path).exists():
            raise FileNotFoundError(f"Not found: {path}")
    df, meta = data.load_sav(data_path)
    config = data.load_bank_config(config_path)
    dictionary = data.load_dictionary(dictionary_path)
    if month is None:
        months = data.available_months(df)
        if not months:
            raise ValueError(f"{data_path.name} has no months in it.")
        month = months[-1]

    clean_df, results = checks.check_data(
        df, meta, dictionary, config, month, data_path, history_dir)
    report = None
    if not checks.has_failures(results):
        report = calculations.compute_report(clean_df, config, month)
        results += checks.check_report(report, clean_df, config)
        if checks.has_failures(results):
            report = None  # never show figures that failed their own arithmetic
    return MonthRun(month, data_path, results, report, clean_df)
