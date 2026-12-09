"""Reading the Fieldline delivery, and month arithmetic.

No figures are calculated here. Everything is kept in numeric codes because
the report spec is written in codes; value labels stay in the metadata for
checks and display.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import pyreadstat
import yaml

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


# --- Brand configuration (config/bank_codes.yml) ---------------------------

# The template has exactly five brand rows (Summary and Trend A5:A9).
BRAND_ROWS = 5


@dataclass(frozen=True)
class Brand:
    name: str
    codes: tuple[int, ...]
    provisional: str | None = None  # set while a mapping awaits sign-off


@dataclass(frozen=True)
class BankConfig:
    brands: tuple[Brand, ...]  # report order
    other_codes: tuple[int, ...]  # in Total market, no row of their own

    def known_codes(self) -> set[int]:
        """Every main_bank code the report knows what to do with."""
        return {c for b in self.brands for c in b.codes} | set(self.other_codes)


def _int_codes(value, where: str) -> tuple[int, ...]:
    if not isinstance(value, list) or not value:
        raise ValueError(f"{where}: codes must be a non-empty list")
    # bool is a subclass of int; `yes` in YAML must not become code 1.
    if not all(isinstance(c, int) and not isinstance(c, bool) for c in value):
        raise ValueError(f"{where}: codes must be whole numbers, got {value}")
    return tuple(value)


def load_bank_config(path: Path) -> BankConfig:
    """Read bank_codes.yml. Refuses a config the report can't use.

    The mapping is hand-edited (it is where the account team's Kestrel
    decision is recorded), so mistakes are caught here in plain words rather
    than surfacing as odd figures.
    """
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    brands = []
    for i, entry in enumerate(raw.get("brands") or [], start=1):
        name = str(entry.get("name") or "").strip()
        if not name:
            raise ValueError(f"{path}: brand {i} has no name")
        provisional = entry.get("provisional")
        brands.append(Brand(
            name=name,
            codes=_int_codes(entry.get("codes"), f"{path}: brand '{name}'"),
            provisional=str(provisional).strip() if provisional else None,
        ))
    if len(brands) != BRAND_ROWS:
        raise ValueError(
            f"{path}: expected {BRAND_ROWS} brands (the template has "
            f"{BRAND_ROWS} brand rows), found {len(brands)}"
        )
    other = raw.get("other_codes") or []
    other_codes = _int_codes(other, f"{path}: other_codes") if other else ()

    # A code counted in two rows would put the same people in both.
    seen: dict[int, str] = {}
    for owner, codes in [(b.name, b.codes) for b in brands] + [("other_codes", other_codes)]:
        for c in codes:
            if c in seen:
                raise ValueError(
                    f"{path}: code {c} is listed under both '{seen[c]}' and '{owner}'"
                )
            seen[c] = owner
    return BankConfig(brands=tuple(brands), other_codes=other_codes)


# --- Data dictionary (inputs/data_dictionary.csv) ---------------------------

@dataclass(frozen=True)
class Dictionary:
    variable_labels: dict[str, str]  # variable -> question wording
    codes: dict[str, dict[int, str]]  # variable -> {code: label}; "" if unlabelled


def load_dictionary(path: Path) -> Dictionary:
    """Read the data dictionary: one row per variable, or per code of it.

    Variables with no codes (resp_id, weight, ...) appear in
    variable_labels but not in codes.
    """
    variable_labels: dict[str, str] = {}
    codes: dict[str, dict[int, str]] = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            var = row["variable"].strip()
            variable_labels.setdefault(var, row["label"].strip())
            if row["code"].strip():
                codes.setdefault(var, {})[int(row["code"])] = row["code_label"].strip()
    return Dictionary(variable_labels=variable_labels, codes=codes)
