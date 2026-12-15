# Where the numbers come from

| Claim | Evidence in this repository |
|---|---|
| Protocol is the MOT20 half split | `docs/PROTOCOL.md`, `protocol/gt/`, `evidence/gt_frame_ranges.csv` |
| Fixed, score-only and score+occlusion variants exist | `src/main.py`, `src/trackers/integrated_ocsort_embedding/ocsort.py`, `patches/ocsort_changes.diff` |
| Score-plus-occlusion rule was active | `results/logs/ocsort_reliability/alpha_log.csv`, `evidence/activation_summary.csv` |
| Fixed control stayed at 0.95 | `results/logs/ocsort_fixed/alpha_log.csv`, `evidence/activation_summary.csv` |
| Detector cache and replay are valid | `evidence/checksums.txt`, `evidence/canonical_cache_hash.txt`, `evidence/baseline_replay_hashes.csv`, `results/logs/ocsort_base_replay.log` |
| Main metrics | `docs/RESULTS.md`, `paper/TEIT2026_A04_OCSORT_Article.tex` |
| Matched-range metrics (branch) | `evidence/matched_metrics.csv`, `docs/RESULTS.md` |
| Occlusion coefficient audit (branch) | `evidence/coefficient_audit.csv`, `results/logs/matched/` (full component logs in the `v1.1.0` release asset) |
| Overlap-event recovery (branch) | `evidence/recovery_metric.csv`, `scripts/recovery_metric.py` |
| Qualitative examples (branch) | `results/figures/qualitative_examples.pdf`, `results/figures/qualitative_examples_cases.json` |
| Per-sequence values | `scripts/per_sequence_metrics.csv`, `paper/TEIT2026_A04_OCSORT_Article.tex` |
| Timing values | `evidence/timing_summary.csv`, `results/logs/timing_*.log` |
| Code changes | `patches/ocsort_changes.diff`, `docs/CODE_GUIDE.md` |
| Implementation discrepancy | `docs/IMPLEMENTATION_AUDIT.md` |

The folder name `results/logs/ocsort_reliability` and the flag name `reliability`
are historical. The run used score and current-frame occlusion only.

Raw tracker output files are not included in the git tree because they are
about 103 MB. They are attached to release `v1.0.0` as
`ocsort_raw_outputs.zip`:
https://github.com/AhmedOL0/teit2026-ocsort-reliability/releases/tag/v1.0.0
