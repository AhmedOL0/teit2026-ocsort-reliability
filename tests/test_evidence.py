"""Checks on the small evidence files and repository hygiene."""

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_option_a_activation_summary_is_preserved():
    path = ROOT / "evidence" / "activation_summary_option_a.csv"
    rows = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            rows[row["variant"]] = row

    assert rows["fixed"]["adaptive_detections"] == "0"
    assert rows["score"]["adaptive_detections"] == "501808"
    assert rows["score_occlusion"]["adaptive_detections"] == "500895"
    assert rows["score_occlusion"]["activation_rate"] == "0.9982"


def test_validation_search_summary():
    path = ROOT / "evidence" / "validation_search_metrics.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    assert len(rows) == 7
    assert {row["sequence_1"] for row in rows} == {"MOT20-01"}
    assert {row["sequence_2"] for row in rows} == {"MOT20-02"}
    assert {row["frames"] for row in rows} == {"1607"}
    values = {
        (row["variant"], row["alpha_min"]): float(row["value"])
        for row in rows
    }
    assert values == {
        ("fixed_rate", ""): 61.41,
        ("score_only", "0.80"): 61.15,
        ("score_only", "0.85"): 61.42,
        ("score_only", "0.90"): 61.41,
        ("score_occlusion", "0.80"): 61.43,
        ("score_occlusion", "0.85"): 61.37,
        ("score_occlusion", "0.90"): 61.57,
    }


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
    assert "releases/tag/v1.2.0" in readme
    assert "| OC-SORT baseline | 53.01 | 53.12 | 64.07 | 69.58 | 1159 | 7821 |" in readme
    assert "| + matched score + occlusion (union) | 53.45 | 53.89 | 64.12 | 70.11 | 1076 | 7761 |" in readme
    assert "| + full (smoothing + staleness) | 53.46 | 53.90 | 64.12 | 70.13 | 1077 | 7761 |" in readme


def test_matched_evidence_files():
    metrics = {}
    with (ROOT / "evidence" / "matched_metrics.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 65  # 13 combined + 52 per-sequence
    for row in rows:
        if row["seq"] == "COMBINED":
            metrics[row["variant"]] = row
    assert metrics["scoreocc"]["HOTA"] == "53.45"
    assert metrics["scoreocc"]["IDF1"] == "70.11"
    assert metrics["full"]["IDSW"] == "1077"

    with (ROOT / "evidence" / "coefficient_audit.csv").open(newline="", encoding="utf-8") as handle:
        audit = {r["run"]: r for r in csv.DictReader(handle)}
    assert abs(float(audit["ocsort_reliability_m"]["mean_alpha_applied"]) - 0.93403) < 1e-4
    assert abs(float(audit["ocsort_reliability_m"]["pct_abs_delta_gt_0.01"]) - 59.80) < 0.05

    with (ROOT / "evidence" / "recovery_metric.csv").open(newline="", encoding="utf-8") as handle:
        recovery = [r for r in csv.DictReader(handle) if r["event_length"] == "all"]
    by_variant = {r["variant"]: r for r in recovery}
    assert by_variant["scoreocc"]["recovery_rate"] == "0.9322"
    assert by_variant["base"]["n_events"] == "3334"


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
