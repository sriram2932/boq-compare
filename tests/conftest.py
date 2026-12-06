"""Shared fixtures for the boq-compare tests."""

from pathlib import Path

import pytest

from boq_compare.model import load_boq

ROOT = Path(__file__).resolve().parents[1]


def write_boq(tmp_path: Path, name: str, rows: list[dict]) -> Path:
    """Write a small BOQ CSV and return its path."""
    import csv

    path = tmp_path / name
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["Item", "Trade", "Description", "Unit", "Quantity", "Rate", "Amount"],
        )
        writer.writeheader()
        writer.writerows(rows)
    return path


@pytest.fixture
def two_bidders(tmp_path):
    rows_a = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 100, "Rate": 160, "Amount": 16000},
        {"Item": "2", "Trade": "Concrete", "Description": "Formwork",
         "Unit": "m2", "Quantity": 200, "Rate": 45, "Amount": 9000},
    ]
    rows_b = [
        {"Item": "1", "Trade": "Concrete", "Description": "Grade 30 concrete",
         "Unit": "m3", "Quantity": 100, "Rate": 170, "Amount": 17000},
        {"Item": "2", "Trade": "Concrete", "Description": "Formwork",
         "Unit": "m2", "Quantity": 200, "Rate": 50, "Amount": 10000},
    ]
    return (
        load_boq(write_boq(tmp_path, "a.csv", rows_a), bidder="Alpha"),
        load_boq(write_boq(tmp_path, "b.csv", rows_b), bidder="Beta"),
    )


@pytest.fixture
def sample_dir():
    return ROOT / "data"
