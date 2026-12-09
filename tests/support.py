"""Shared test fixtures-in-code.

The live config/bank_codes.yml records the Kestrel decision (code 14 mapped,
provisional). Many tests are about what happens *before* that decision, so
they use PRE_DECISION_CONFIG: the live config with code 14 and the
provisional note taken out, as it stood when October first arrived.
"""
from __future__ import annotations

import dataclasses
from pathlib import Path

import yaml

import data

ROOT = Path(__file__).resolve().parent.parent
LIVE_CONFIG_PATH = ROOT / "config" / "bank_codes.yml"
DATA_DIR = ROOT / "data"
KESTREL_NEW_CODE = 14

LIVE_CONFIG = data.load_bank_config(LIVE_CONFIG_PATH)
PRE_DECISION_CONFIG = dataclasses.replace(LIVE_CONFIG, brands=tuple(
    dataclasses.replace(
        b, codes=tuple(c for c in b.codes if c != KESTREL_NEW_CODE), provisional=None)
    for b in LIVE_CONFIG.brands
))


def write_config(config: data.BankConfig, path: Path) -> Path:
    """Write a BankConfig back out as bank_codes.yml, for run_month and the CLI."""
    raw = {
        "brands": [
            {"name": b.name, "codes": list(b.codes),
             **({"provisional": b.provisional} if b.provisional else {})}
            for b in config.brands
        ],
        "other_codes": list(config.other_codes),
    }
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    return path


def have_supplied_files() -> bool:
    import pipeline
    return bool(list(DATA_DIR.glob("*.sav"))) and pipeline.DEFAULT_DICTIONARY.exists()
