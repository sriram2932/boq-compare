"""Tests for loading BOQ CSVs."""

import pytest

from boq_compare.model import load_boq, normalise_description, parse_number
from tests.conftest import write_boq


def test_normalise_description():
    assert normalise_description("Grade 30 concrete, foundations") == (
        "grade 30 concrete foundations"
    )
    assert normalise_description("  Paint,  emulsion   2 coats ") == (
        "paint emulsion 2 coats"
    )
    assert normalise_description("Ceramic floor tiling 600x600") == (
        "ceramic floor tiling 600x600"
    )


def test_parse_number_formats():
    assert parse_number("$1,234.50", "rate", 2) == 1234.50
    assert parse_number("SGD 2,000", "rate", 2) == 2000.0
    assert parse_number("(500.00)", "rate", 2) == -500.0
    assert parse_number("", "rate", 2) is None
    assert parse_number(None, "rate", 2) is None


def test_parse_number_bad_value():
    with pytest.raises(ValueError, match="not a number"):
        parse_number("abc", "rate", 5)


def test_load_basic(tmp_path):
    rows = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 100, "Rate": 160, "Amount": 16000},
    ]
    boq = load_boq(write_boq(tmp_path, "a.csv", rows), bidder="Alpha")
    assert boq.name == "Alpha"
    assert len(boq.items) == 1
    assert boq.items[0].amount == 16000
    assert boq.total == 16000


def test_load_header_aliases(tmp_path):
    import csv

    path = tmp_path / "alias.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Ref", "Section", "Item description", "UoM", "Qty", "Unit rate"])
        writer.writerow(["1", "Concrete", "Grade 30 concrete", "m3", 100, 160])
    boq = load_boq(path)
    assert boq.items[0].description == "Grade 30 concrete"
    assert boq.items[0].trade == "Concrete"
    assert boq.total == 16000


def test_load_missing_required_column(tmp_path):
    import csv

    path = tmp_path / "bad.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Description", "Unit", "Quantity"])
        writer.writerow(["Grade 30 concrete", "m3", 100])
    with pytest.raises(ValueError, match="missing required column"):
        load_boq(path)


def test_load_missing_file():
    with pytest.raises(FileNotFoundError):
        load_boq("no-such-file.csv")


def test_load_blank_rate_is_unpriced(tmp_path):
    rows = [
        {"Item": "1", "Trade": "Finishes", "Description": "Aluminium windows",
         "Unit": "m2", "Quantity": 210, "Rate": "", "Amount": ""},
    ]
    boq = load_boq(write_boq(tmp_path, "a.csv", rows), bidder="Alpha")
    assert boq.items[0].rate is None
    assert boq.items[0].amount == 0.0
    assert boq.total == 0.0


def test_amount_mismatch_warns_and_recomputes(tmp_path):
    rows = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 100, "Rate": 160, "Amount": 99999},
    ]
    boq = load_boq(write_boq(tmp_path, "a.csv", rows), bidder="Alpha")
    assert boq.items[0].amount == 16000
    assert len(boq.warnings) == 1
    assert "does not match quantity x rate" in boq.warnings[0]


def test_load_empty_file(tmp_path):
    import csv

    path = tmp_path / "empty.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Description", "Unit", "Quantity", "Rate"])
    with pytest.raises(ValueError, match="no priced items"):
        load_boq(path)


def test_load_default_bidder_name_from_filename(tmp_path):
    rows = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 100, "Rate": 160, "Amount": 16000},
    ]
    boq = load_boq(write_boq(tmp_path, "apex_builders.csv", rows))
    assert boq.name == "Apex Builders"
