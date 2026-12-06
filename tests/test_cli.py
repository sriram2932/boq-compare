"""Tests for the command line interface."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VENV_PYTHON = (
    Path.home()
    / "workspace/goals/remote-writer-and-ai-training-job-applications"
    / "hidden_files/costtrack-venv/bin/python"
)


def run_cli(*args, cwd=None):
    return subprocess.run(
        [str(VENV_PYTHON), "-m", "boq_compare", *args],
        capture_output=True,
        text=True,
        cwd=cwd or ROOT,
    )


def test_cli_compare_sample_data(sample_dir):
    result = run_cli(
        "compare",
        str(sample_dir / "apex_builders.csv"),
        str(sample_dir / "beacon_construction.csv"),
        str(sample_dir / "crestline_contractors.csv"),
        "--names",
        "Apex Builders",
        "Beacon Construction",
        "Crestline Contractors",
    )
    assert result.returncode == 0, result.stderr
    assert "Apex Builders: SGD 1,344,050.00" in result.stdout
    assert "Beacon Construction: SGD 1,279,014.70" in result.stdout
    assert "Ceramic floor tiling, 600x600" in result.stdout
    assert "Grade 30 concrete, foundations" in result.stdout


def test_cli_writes_markdown_and_json(tmp_path, sample_dir):
    md_path = tmp_path / "report.md"
    json_path = tmp_path / "report.json"
    result = run_cli(
        "compare",
        str(sample_dir / "apex_builders.csv"),
        str(sample_dir / "beacon_construction.csv"),
        "--markdown",
        str(md_path),
        "--json",
        str(json_path),
    )
    assert result.returncode == 0, result.stderr
    assert "BOQ comparison" in md_path.read_text()
    data = json.loads(json_path.read_text())
    assert data["bidders"] == ["Apex Builders", "Beacon Construction"]
    assert len(data["items"]) == 24


def test_cli_missing_file():
    result = run_cli("compare", "no-such.csv", "also-missing.csv")
    assert result.returncode == 2
    assert "error:" in result.stderr


def test_cli_names_must_match_files(sample_dir):
    result = run_cli(
        "compare",
        str(sample_dir / "apex_builders.csv"),
        str(sample_dir / "beacon_construction.csv"),
        "--names",
        "Only One Name",
    )
    assert result.returncode == 2
    assert "--names" in result.stderr


def test_cli_bad_csv(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("Description,Unit\nGrade 30 concrete,m3\n")
    good = tmp_path / "good.csv"
    good.write_text(
        "Description,Unit,Quantity,Rate\nGrade 30 concrete,m3,100,160\n"
    )
    result = run_cli("compare", str(good), str(bad))
    assert result.returncode == 2
    assert "missing required column" in result.stderr
