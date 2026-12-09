"""C19: past months haven't changed since the previous delivery.

Each delivery re-sends every month from July 2025. If Fieldline re-weight or
correct an old month, figures already sent to the client would now come out
differently, and nothing else in the build would notice. After each
successful build a fingerprint of every month (rows, weight sum, a hash of
the rows) is saved to output/history/<delivery month>.json; the next
delivery is compared with the newest earlier one.

Only build_report.py writes snapshots, and only after a workbook is saved.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from data import Month, available_months, month_long

from .base import CheckResult, Severity


def _month_hash(rows: pd.DataFrame) -> str:
    """Order-independent hash of a month's rows: same answers, same hash."""
    canonical = rows.sort_values("resp_id")[sorted(rows.columns)]
    return hashlib.sha256(canonical.to_csv(index=False).encode("utf-8")).hexdigest()


def fingerprint_months(df: pd.DataFrame) -> dict[Month, dict]:
    return {
        int(m): {
            "rows": int(len(rows)),
            "weight_sum": round(float(rows["weight"].sum()), 4),
            "sha256": _month_hash(rows),
        }
        for m, rows in df.groupby(df["wave_month"].astype(int))
    }


def delivery_month(df: pd.DataFrame) -> Month:
    """A delivery is named after the latest month it contains."""
    return available_months(df)[-1]


def write_snapshot(df: pd.DataFrame, history_dir: Path) -> Path:
    history_dir = Path(history_dir)
    history_dir.mkdir(parents=True, exist_ok=True)
    path = history_dir / f"{delivery_month(df)}.json"
    fingerprints = {str(m): fp for m, fp in fingerprint_months(df).items()}
    path.write_text(json.dumps(fingerprints, indent=2), encoding="utf-8")
    return path


def load_baseline(history_dir: Path, delivery: Month) -> tuple[Month, dict[Month, dict]] | None:
    """The newest snapshot from a delivery before this one, if any."""
    earlier = sorted(
        int(p.stem) for p in Path(history_dir).glob("*.json")
        if p.stem.isdigit() and int(p.stem) < delivery
    )
    if not earlier:
        return None
    text = (Path(history_dir) / f"{earlier[-1]}.json").read_text(encoding="utf-8")
    return earlier[-1], {int(m): fp for m, fp in json.loads(text).items()}


def check_history_moved(df: pd.DataFrame, history_dir: Path) -> CheckResult:
    delivery = delivery_month(df)
    baseline = load_baseline(history_dir, delivery)
    if baseline is None:
        return CheckResult(
            "C19", "history_moved", Severity.WARN,
            "No earlier delivery on record to compare with, so a change to past months "
            "would not be noticed this time.",
            "Nothing to do now: this build saves the record the next delivery is "
            "compared with. If Fieldline can re-send last month's file, run it first.",
        )
    base_month, before = baseline
    now = fingerprint_months(df)
    changes = []
    for m, old in sorted(before.items()):
        new = now.get(m)
        if new is None:
            changes.append(f"{month_long(m)} is missing")
        elif new["rows"] != old["rows"]:
            changes.append(f"{month_long(m)} went from {old['rows']} to {new['rows']} interviews")
        elif new["sha256"] != old["sha256"]:
            weights = (f", weights now add up to {new['weight_sum']:.1f} "
                       f"(was {old['weight_sum']:.1f})"
                       if abs(new["weight_sum"] - old["weight_sum"]) > 1e-3 else "")
            changes.append(f"{month_long(m)} has changed answers or weights{weights}")
    if not changes:
        return CheckResult(
            "C19", "history_moved", Severity.PASS,
            f"Every month in the {month_long(base_month)} delivery is unchanged "
            f"({len(before)} months checked).",
        )
    return CheckResult(
        "C19", "history_moved", Severity.WARN,
        f"Since the {month_long(base_month)} delivery: {'; '.join(changes)}. Figures "
        "already sent for those months would now come out differently.",
        "Ask Fieldline why past months changed. Tell the account team before sending "
        "if a published figure moves.",
    )
