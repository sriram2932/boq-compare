"""Tests for the line by line comparison."""

import pytest

from boq_compare.compare import compare
from boq_compare.model import load_boq
from tests.conftest import write_boq


def _three_bidders(tmp_path):
    def rows(rate_concrete, rate_formwork, extra=None):
        data = [
            {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
             "Unit": "m3", "Quantity": 100, "Rate": rate_concrete,
             "Amount": 100 * rate_concrete},
            {"Item": "2", "Trade": "Concrete", "Description": "Formwork",
             "Unit": "m2", "Quantity": 200, "Rate": rate_formwork,
             "Amount": 200 * rate_formwork},
        ]
        if extra:
            data.append(extra)
        return data

    a = load_boq(write_boq(tmp_path, "a.csv", rows(160, 45)), bidder="Alpha")
    b = load_boq(write_boq(tmp_path, "b.csv", rows(170, 50)), bidder="Beta")
    c = load_boq(write_boq(tmp_path, "c.csv", rows(260, 46)), bidder="Gamma")
    return a, b, c


def test_totals_and_ranking(two_bidders):
    result = compare(list(two_bidders))
    assert result.totals == {"Alpha": 25000, "Beta": 27000}
    assert result.ranking == ["Alpha", "Beta"]


def test_median_and_spread(two_bidders):
    result = compare(list(two_bidders))
    concrete = next(i for i in result.items if "concrete" in i.description)
    assert concrete.median_rate == 165
    assert concrete.spread_pct == pytest.approx((170 - 160) / 165 * 100)


def test_outlier_flags(tmp_path):
    result = compare(list(_three_bidders(tmp_path)))
    concrete = next(i for i in result.items if "concrete" in i.description)
    assert concrete.median_rate == 170
    assert concrete.flags["Gamma"] == "HIGH"
    assert concrete.flags["Alpha"] == ""
    assert concrete.flags["Beta"] == ""
    formwork = next(i for i in result.items if i.description == "Formwork")
    assert all(flag == "" for flag in formwork.flags.values())


def test_low_outlier(tmp_path):
    def rows(rate):
        return [
            {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
             "Unit": "m3", "Quantity": 100, "Rate": rate, "Amount": 100 * rate},
        ]

    a = load_boq(write_boq(tmp_path, "a.csv", rows(160)), bidder="Alpha")
    b = load_boq(write_boq(tmp_path, "b.csv", rows(165)), bidder="Beta")
    c = load_boq(write_boq(tmp_path, "c.csv", rows(90)), bidder="Gamma")
    result = compare([a, b, c])
    item = result.items[0]
    assert item.flags["Gamma"] == "LOW"
    assert item.flags["Alpha"] == ""
    assert len(result.outliers) == 1


def test_missing_and_unpriced(tmp_path):
    rows_a = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 100, "Rate": 160, "Amount": 16000},
        {"Item": "2", "Trade": "Concrete", "Description": "Formwork",
         "Unit": "m2", "Quantity": 200, "Rate": "", "Amount": ""},
    ]
    rows_b = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 100, "Rate": 170, "Amount": 17000},
    ]
    a = load_boq(write_boq(tmp_path, "a.csv", rows_a), bidder="Alpha")
    b = load_boq(write_boq(tmp_path, "b.csv", rows_b), bidder="Beta")
    result = compare([a, b])
    formwork = next(i for i in result.items if i.description == "Formwork")
    assert formwork.flags["Alpha"] == "UNPRICED"
    assert formwork.flags["Beta"] == "MISSING"
    assert len(result.missing) == 1
    assert len(result.unpriced) == 1


def test_like_for_like_excludes_items_not_priced_by_all(tmp_path):
    # Regression test: a missing item must not count towards like for like.
    # Alpha totals 25,000 and Beta 27,000, but Beta skipped the formwork,
    # so like for like is concrete only: Alpha 16,000, Beta 17,000.
    rows_a = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 100, "Rate": 160, "Amount": 16000},
        {"Item": "2", "Trade": "Concrete", "Description": "Formwork",
         "Unit": "m2", "Quantity": 200, "Rate": 45, "Amount": 9000},
    ]
    rows_b = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 100, "Rate": 170, "Amount": 17000},
    ]
    a = load_boq(write_boq(tmp_path, "a.csv", rows_a), bidder="Alpha")
    b = load_boq(write_boq(tmp_path, "b.csv", rows_b), bidder="Beta")
    result = compare([a, b])
    assert result.like_for_like_totals == {"Alpha": 16000, "Beta": 17000}
    assert result.like_for_like_ranking == ["Alpha", "Beta"]


def test_like_for_like_can_flip_the_ranking(tmp_path):
    # Beta looks cheaper on total because it skipped a big item, but on
    # like for like Alpha is cheaper. This is the comparison that matters.
    rows_a = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 100, "Rate": 160, "Amount": 16000},
        {"Item": "2", "Trade": "Concrete", "Description": "Formwork",
         "Unit": "m2", "Quantity": 200, "Rate": 45, "Amount": 9000},
    ]
    rows_b = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 100, "Rate": 150, "Amount": 15000},
    ]
    a = load_boq(write_boq(tmp_path, "a.csv", rows_a), bidder="Alpha")
    b = load_boq(write_boq(tmp_path, "b.csv", rows_b), bidder="Beta")
    result = compare([a, b])
    assert result.ranking == ["Beta", "Alpha"]
    assert result.like_for_like_ranking == ["Beta", "Alpha"]
    assert result.like_for_like_totals == {"Alpha": 16000, "Beta": 15000}


def test_trade_totals_and_rankings(two_bidders):
    result = compare(list(two_bidders))
    assert result.trade_totals == {"Concrete": {"Alpha": 25000, "Beta": 27000}}
    assert result.trade_rankings == {"Concrete": ["Alpha", "Beta"]}


def test_matching_ignores_wording_differences(tmp_path):
    rows_a = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete, foundations",
         "Unit": "m3", "Quantity": 100, "Rate": 160, "Amount": 16000},
    ]
    rows_b = [
        {"Item": "1", "Trade": "Concrete", "Description": "grade 30 concrete foundations",
         "Unit": "m3", "Quantity": 100, "Rate": 170, "Amount": 17000},
    ]
    a = load_boq(write_boq(tmp_path, "a.csv", rows_a), bidder="Alpha")
    b = load_boq(write_boq(tmp_path, "b.csv", rows_b), bidder="Beta")
    result = compare([a, b])
    assert len(result.items) == 1
    assert result.items[0].median_rate == 165


def test_quantity_mismatch_flagged(tmp_path):
    rows_a = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 100, "Rate": 160, "Amount": 16000},
    ]
    rows_b = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 120, "Rate": 160, "Amount": 19200},
    ]
    a = load_boq(write_boq(tmp_path, "a.csv", rows_a), bidder="Alpha")
    b = load_boq(write_boq(tmp_path, "b.csv", rows_b), bidder="Beta")
    result = compare([a, b])
    assert len(result.quantity_mismatches) == 1


def test_only_one_bidder_item(tmp_path):
    a, b, c = _three_bidders(tmp_path)
    extra = {"Item": "9", "Trade": "Finishes", "Description": "Extra door",
             "Unit": "nr", "Quantity": 2, "Rate": 900, "Amount": 1800}
    c2 = load_boq(
        write_boq(tmp_path, "c2.csv", [
            {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
             "Unit": "m3", "Quantity": 100, "Rate": 260, "Amount": 26000},
            {"Item": "2", "Trade": "Concrete", "Description": "Formwork",
             "Unit": "m2", "Quantity": 200, "Rate": 46, "Amount": 9200},
            extra,
        ]),
        bidder="Gamma",
    )
    result = compare([a, b, c2])
    assert len(result.only_one_bidder) == 1
    assert result.only_one_bidder[0].description == "Extra door"


def test_errors(two_bidders):
    with pytest.raises(ValueError, match="at least two BOQs"):
        compare([])
    with pytest.raises(ValueError, match="between 0 and 1"):
        compare(list(two_bidders), threshold=2)


def test_duplicate_bidder_names(two_bidders):
    a, b = two_bidders
    b.name = "Alpha"
    with pytest.raises(ValueError, match="unique"):
        compare([a, b])


def test_sample_data_numbers(sample_dir):
    """The real numbers from the bundled sample data."""
    boqs = [
        load_boq(sample_dir / "apex_builders.csv", bidder="Apex Builders"),
        load_boq(sample_dir / "beacon_construction.csv", bidder="Beacon Construction"),
        load_boq(sample_dir / "crestline_contractors.csv", bidder="Crestline Contractors"),
    ]
    result = compare(boqs)
    assert len(result.items) == 25
    assert result.totals["Apex Builders"] == pytest.approx(1344050.00)
    assert result.totals["Beacon Construction"] == pytest.approx(1351128.70)
    assert result.totals["Crestline Contractors"] == pytest.approx(1537587.90)
    assert result.ranking[0] == "Apex Builders"
    # Like for like flips the top two: Beacon is cheapest once the
    # unpriced and missing items are left out.
    assert result.like_for_like_ranking[0] == "Beacon Construction"
    assert result.like_for_like_totals["Beacon Construction"] == pytest.approx(1279014.70)
    assert len(result.outliers) == 2
    flagged = {(item.description, name) for item, name, _, _ in result.outliers}
    assert ("Ceramic floor tiling, 600x600", "Crestline Contractors") in flagged
    assert ("Grade 30 concrete, foundations", "Beacon Construction") in flagged
    assert len(result.missing) == 3
    assert len(result.unpriced) == 1
    assert len(result.only_one_bidder) == 1
