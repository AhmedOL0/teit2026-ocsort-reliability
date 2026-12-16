"""Checks on the small evidence files and repository hygiene."""

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_activation_summary():
    path = ROOT / "evidence" / "activation_summary.csv"
    rows = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            rows[row["variant"]] = row

    assert rows["fixed"]["adaptive_detections"] == "0"
    assert rows["score"]["adaptive_detections"] == "501808"
    assert rows["score_occlusion"]["adaptive_detections"] == "500895"
    assert rows["score_occlusion"]["activation_rate"] == "0.9982"


def test_per_sequence_rows():
    path = ROOT / "scripts" / "per_sequence_metrics.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    assert len(rows) == 16
    assert {row["sequence"] for row in rows} == {
        "MOT20-01",
        "MOT20-02",
        "MOT20-03",
        "MOT20-05",
    }


def test_readme_main_numbers():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "tree/matched-range-experiment" in readme
    assert "releases/tag/v1.2.0" in readme
    assert "| OC-SORT baseline | 53.01 | 53.12 | 64.07 | 69.58 | 1159 | 7821 |" in readme
    assert "| Matched score + occlusion | 53.45 | 53.89 | 64.12 | 70.11 | 1076 | 7761 |" in readme
    assert "| Full (smoothing + staleness) | 53.46 | 53.90 | 64.12 | 70.13 | 1077 | 7761 |" in readme


def test_docs_have_no_em_dash():
    for path in [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]:
        text = path.read_text(encoding="utf-8")
        assert "\u2014" not in text, path


def test_text_files_have_no_local_user_path():
    pattern = re.compile(r"C:\\Users\\")
    folders = [ROOT / "docs", ROOT / "scripts", ROOT / "evidence", ROOT / "results" / "logs"]
    for folder in folders:
        for path in folder.rglob("*"):
            if path.is_file() and path.suffix.lower() in {".md", ".py", ".txt", ".csv", ".log"}:
                text = path.read_text(encoding="utf-8", errors="ignore")
                assert not pattern.search(text), path
