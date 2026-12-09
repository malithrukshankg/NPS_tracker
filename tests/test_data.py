from pathlib import Path

import pytest

import data

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CONFIG = ROOT / "config" / "bank_codes.yml"
DICTIONARY = ROOT / "inputs" / "data_dictionary.csv"


@pytest.fixture(scope="module")
def loaded():
    if not list(DATA_DIR.glob("*.sav")):
        pytest.skip("supplied .sav not present (data/ is gitignored)")
    return data.load_sav(data.find_data_file(DATA_DIR))


def test_months_cover_jul25_to_oct26(loaded):
    df, _ = loaded
    months = data.available_months(df)
    assert months[0] == 202507 and months[-1] == 202610
    assert len(months) == 16


def test_row_counts(loaded):
    df, _ = loaded
    assert len(df) == 7240
    assert (df["wave_month"] == 202610).sum() == 490


def test_dont_know_kept_as_99(loaded):
    df, _ = loaded
    assert (df["nps_rec"] == 99).any()
    assert df["nps_rec"].notna().all()


def test_shift_month():
    assert data.shift_month(202601, -1) == 202512
    assert data.shift_month(202610, -14) == 202508
    assert data.shift_month(202512, 1) == 202601


def test_month_labels():
    assert data.month_short(202610) == "Oct-26"
    assert data.month_long(202610) == "October 2026"


@pytest.mark.parametrize("text", ["2026-10", "202610", " 2026-10 "])
def test_parse_month(text):
    assert data.parse_month(text) == 202610


@pytest.mark.parametrize("text", ["2026-13", "Oct 2026", "26-10"])
def test_parse_month_rejects(text):
    with pytest.raises(ValueError):
        data.parse_month(text)


# --- config and dictionary ---------------------------------------------------

def test_bank_config_loads_five_brands_in_report_order():
    config = data.load_bank_config(CONFIG)
    assert [b.name for b in config.brands] == [
        "Corvale Bank", "Northgate Bank", "Harbourline",
        "Kestrel Mutual", "Copperfield Bank",
    ]
    # Kestrel decision recorded (step 14): code 14 joined to Kestrel Mutual,
    # provisional until the account team confirms.
    assert config.known_codes() == {1, 2, 3, 4, 5, 14, 97}
    kestrel = config.brands[3]
    assert kestrel.codes == (4, 14) and "Kestrel Bank" in kestrel.provisional
    assert all(b.provisional is None for b in config.brands if b is not kestrel)


def test_pre_decision_config_is_what_october_arrived_with():
    from support import PRE_DECISION_CONFIG
    assert PRE_DECISION_CONFIG.known_codes() == {1, 2, 3, 4, 5, 97}
    assert all(b.provisional is None for b in PRE_DECISION_CONFIG.brands)


def _write_config(tmp_path, text):
    path = tmp_path / "bank_codes.yml"
    path.write_text(text, encoding="utf-8")
    return path


_FIVE = "".join(f"  - name: B{i}\n    codes: [{i}]\n" for i in range(1, 6))


def test_bank_config_reads_provisional_note(tmp_path):
    text = _FIVE.replace("codes: [4]", "codes: [4, 14]\n    provisional: pending sign-off")
    config = data.load_bank_config(_write_config(tmp_path, "brands:\n" + text))
    assert config.brands[3].codes == (4, 14)
    assert config.brands[3].provisional == "pending sign-off"
    assert config.other_codes == ()


@pytest.mark.parametrize("text, message", [
    ("brands:\n" + _FIVE.replace("  - name: B5\n    codes: [5]\n", ""), "expected 5 brands"),
    ("brands:\n" + _FIVE.replace("codes: [5]", "codes: [4]"), "code 4 is listed under both"),
    ("brands:\n" + _FIVE + "other_codes: [1]\n", "code 1 is listed under both"),
    ("brands:\n" + _FIVE.replace("codes: [5]", "codes: []"), "non-empty list"),
    ("brands:\n" + _FIVE.replace("codes: [5]", "codes: [five]"), "whole numbers"),
])
def test_bank_config_rejects_bad_config(tmp_path, text, message):
    with pytest.raises(ValueError, match=message):
        data.load_bank_config(_write_config(tmp_path, text))


def test_dictionary_loads():
    if not DICTIONARY.exists():
        pytest.skip("inputs/ is gitignored")
    d = data.load_dictionary(DICTIONARY)
    assert d.variable_labels["main_bank"] == "Q1. Which is your main bank?"
    assert set(d.codes["main_bank"]) == {1, 2, 3, 4, 5, 97}
    assert 14 not in d.codes["main_bank"]  # the unannounced Kestrel code
    assert d.codes["main_bank"][4] == "Kestrel Mutual"
    assert set(d.codes["nps_rec"]) == set(range(11)) | {99}
    assert d.codes["nps_rec"][99] == "Don't know"
    assert "weight" in d.variable_labels and "weight" not in d.codes
