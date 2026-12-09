from pathlib import Path

import pytest

import data

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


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
