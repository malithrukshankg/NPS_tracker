"""Reading the Fieldline delivery, and month arithmetic.

No figures are calculated here. Everything is kept in numeric codes because
the report spec is written in codes; value labels stay in the metadata for
checks and display.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pyreadstat

Month = int  # YYYYMM, e.g. 202610

_MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def find_data_file(data_dir: Path) -> Path:
    """Return the newest .sav in data_dir (by modification time).

    Resolved by convention rather than a hardcoded name, because next month's
    delivery will be called ...Nov26.sav (assumptions.md #3).
    """
    files = sorted(Path(data_dir).glob("*.sav"), key=lambda p: p.stat().st_mtime)
    if not files:
        raise FileNotFoundError(f"No .sav file found in {data_dir}")
    return files[-1]


def load_sav(path: Path) -> tuple[pd.DataFrame, pyreadstat.metadata_container]:
    """Read the SPSS file in numeric codes, keeping "don't know" as 99.

    user_missing=True matters: by default pyreadstat turns SPSS user-missing
    values (99 = don't know at nps_rec and sat_overall) into NaN, which makes
    a don't-know indistinguishable from a blank answer.
    """
    df, meta = pyreadstat.read_sav(
        str(path), apply_value_formats=False, user_missing=True
    )
    # Nullable integer so a blank month survives for the checks to report.
    df["wave_month"] = df["wave_month"].astype("Int64")
    return df, meta


def available_months(df: pd.DataFrame) -> list[Month]:
    """Months present in the file, oldest first."""
    return sorted(int(m) for m in df["wave_month"].dropna().unique())


def parse_month(text: str) -> Month:
    """Accept "2026-10" or "202610"; return 202610."""
    digits = text.strip().replace("-", "")
    if len(digits) != 6 or not digits.isdigit():
        raise ValueError(f"Month must look like 2026-10 or 202610, got {text!r}")
    month = int(digits)
    if not 1 <= month % 100 <= 12:
        raise ValueError(f"Not a valid month: {text!r}")
    return month


def shift_month(m: Month, k: int) -> Month:
    """Move m by k months (k may be negative)."""
    index = (m // 100) * 12 + (m % 100 - 1) + k
    return (index // 12) * 100 + index % 12 + 1


def month_long(m: Month) -> str:
    """202610 -> "October 2026"."""
    return f"{_MONTH_NAMES[m % 100 - 1]} {m // 100}"


def month_short(m: Month) -> str:
    """202610 -> "Oct-26"."""
    return f"{_MONTH_NAMES[m % 100 - 1][:3]}-{m // 100 % 100:02d}"
