"""Tests for the text, Markdown and JSON reports."""

import json

import pytest

from boq_compare.compare import compare
from boq_compare.report import render_json, render_markdown, render_text, to_dict


def test_text_report(two_bidders):
    result = compare(list(two_bidders))
    text = render_text(result)
    assert "Alpha: SGD 25,000.00" in text
    assert "Beta: SGD 27,000.00" in text
    assert "1. Alpha" in text
    assert "Like for like totals" in text
    assert "None, every item was priced by every bidder" in text


def test_text_report_flags_problems(tmp_path):
    from boq_compare.model import load_boq
    from tests.conftest import write_boq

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
    text = render_text(compare([a, b]))
    assert "Formwork: Alpha (unpriced)" in text
    assert "Formwork: Beta (missing)" in text


def test_markdown_report(two_bidders):
    result = compare(list(two_bidders))
    text = render_markdown(result)
    assert "# BOQ comparison" in text
    assert "| Alpha | SGD 25,000.00 | SGD 25,000.00 |" in text
    assert "## Line by line" in text
    assert "Grade 30 concrete" in text


def test_json_report(two_bidders):
    result = compare(list(two_bidders))
    data = json.loads(render_json(result))
    assert data["bidders"] == ["Alpha", "Beta"]
    assert data["totals"] == {"Alpha": 25000, "Beta": 27000}
    assert data["ranking"] == ["Alpha", "Beta"]
    assert data["like_for_like_totals"] == {"Alpha": 25000, "Beta": 27000}
    assert len(data["items"]) == 2
    assert data["outliers"] == []
    assert data["missing"] == []
    assert data["unpriced"] == []


def test_to_dict_outlier_detail(tmp_path):
    from boq_compare.model import load_boq
    from tests.conftest import write_boq

    def rows(rate):
        return [
            {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
             "Unit": "m3", "Quantity": 100, "Rate": rate, "Amount": 100 * rate},
        ]

    a = load_boq(write_boq(tmp_path, "a.csv", rows(160)), bidder="Alpha")
    b = load_boq(write_boq(tmp_path, "b.csv", rows(165)), bidder="Beta")
    c = load_boq(write_boq(tmp_path, "c.csv", rows(260)), bidder="Gamma")
    data = to_dict(compare([a, b, c]))
    assert len(data["outliers"]) == 1
    assert data["outliers"][0]["bidder"] == "Gamma"
    assert data["outliers"][0]["deviation_pct"] == pytest.approx(57.6, abs=0.1)
