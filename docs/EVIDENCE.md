# Where the numbers come from

| Claim | Evidence in this repository |
|---|---|
| Protocol is the MOT20 half split | `docs/PROTOCOL.md`, `protocol/gt/`, `evidence/gt_frame_ranges.csv` |
| Fixed, score-only and score+occlusion variants exist | `src/main.py`, `src/trackers/integrated_ocsort_embedding/ocsort.py`, `patches/ocsort_changes.diff` |
| Historical Option A activation summary | `evidence/activation_summary_option_a.csv`, `results/logs/ocsort_reliability/alpha_log.csv` |
| Matched-range component audit | `evidence/coefficient_audit.csv`, `results/logs/matched/` |
| Fixed-rate matched-range control | `results/logs/matched/ocsort_fixed_m/alpha_log.csv`, `evidence/coefficient_audit.csv` |
| Detector cache and replay are valid | `evidence/checksums.txt`, `evidence/canonical_cache_hash.txt`, `evidence/baseline_replay_hashes.csv`, `results/logs/ocsort_base_replay.log` |
| Main metrics | `docs/RESULTS.md`, `paper/TEIT2026_A04_OCSORT_Article.tex` |
| Matched-range metrics | `evidence/matched_metrics.csv`, `docs/RESULTS.md` |
| Full-precision per-sequence MOT20 metrics, paired sequence bootstrap, and raw-output hashes | `evidence/mot20_matched_metrics_full_precision.csv`, `evidence/mot20_sequence_deltas.csv`, `evidence/mot20_sequence_bootstrap.csv`, `evidence/mot20_matched_output_hashes.csv`, `scripts/analyze_mot20_sequence_uncertainty.py` |
| Corrected full-sequence CMC-on metrics | `evidence/fullcmc_metrics.csv` |
| First-half α, gallery, ORB and sparse CMC ablations | `evidence/firsthalf_metrics.csv` |
| Two-sequence temporal validation search (HOTA only) | `evidence/validation_search_metrics.csv`, Article Table V |
| GMC affine comparison and restored SIFT cache verification | `evidence/gmc_candidate_affine_deviation.csv`, `evidence/gmc_sift_verification.csv` |
| Selective extraction and warm FPS | `evidence/embedding_efficiency.csv`, `evidence/embedding_profile_full.csv`, `evidence/embedding_profile_selective.csv` |
| DanceTrack recovery appearance rerun | `evidence/dance_recovery_appearance.csv` |
| DanceTrack full-precision per-sequence metrics, paired bootstrap for six metrics, and leave-one-sequence-out sensitivity | `evidence/dance_metrics_full_precision.csv`, `evidence/dance_sequence_deltas.csv`, `evidence/dance_sequence_bootstrap.csv`, `scripts/build_dance_metrics_full_precision.py`, `scripts/analyze_dance_sequences.py`, `results/figures/dance_sequence_deltas.pdf` |
| Exploratory DanceTrack overlap-exposure moderator analysis | `evidence/dance_overlap_exposure.csv`, `evidence/dance_overlap_moderation.csv`, `scripts/analyze_dance_overlap_moderation.py` |
| Occlusion coefficient audit | `evidence/coefficient_audit.csv`, `results/logs/matched/` (full component logs in the `v1.1.0` release asset) |
| Score-occlusion dependence and gain-change stratification | `evidence/score_occlusion_analysis.csv`, `scripts/score_occlusion_analysis.py` |
| Occlusion-estimate sensitivity to front-box ordering and area ratio | `evidence/occlusion_sensitivity.csv`, `scripts/occlusion_sensitivity.py` |
| Citation and bibliography mapping audit | `scripts/reference_audit.py` |
| MOT20 and DanceTrack overlap-event boundary-consistency denominators and rates | `evidence/recovery_metric.csv`, `evidence/overlap_event_sensitivity.csv`, `evidence/dance_recovery_event_denominators.csv`, `scripts/recovery_metric.py` |
| Qualitative examples | `results/figures/qualitative_examples.pdf`, `results/figures/qualitative_examples_cases.json`, `results/figures/qualitative_examples_labeled.pdf`, `scripts/label_qualitative.py` |
| Per-sequence values | `scripts/per_sequence_metrics.csv`, `paper/TEIT2026_A04_OCSORT_Article.tex` |
| Timing values | `evidence/timing_summary.csv`, `results/logs/timing_*.log` |
| Code changes | `patches/ocsort_changes.diff`, `docs/CODE_GUIDE.md` |
| Implementation discrepancy | `docs/IMPLEMENTATION_AUDIT.md` |

The folder name `results/logs/ocsort_reliability` and the flag name `reliability`
are historical. The run used score and current-frame occlusion only.

The `v1.0.0` archive contains raw outputs for the earlier unmatched-range
experiment. The matched-range study and component logs are in the `v1.1.0`
release; `v1.2.0` adds raw outputs for supplementary full-sequence, DanceTrack,
tuning and recovery runs. The compact CSVs above are the committed evidence
for the current `main` branch.

- [v1.0.0 historical outputs](https://github.com/AhmedOL0/teit2026-ocsort-reliability/releases/tag/v1.0.0)
- [v1.1.0 matched-range study](https://github.com/AhmedOL0/teit2026-ocsort-reliability/releases/tag/v1.1.0)
- [v1.2.0 supplementary outputs](https://github.com/AhmedOL0/teit2026-ocsort-reliability/releases/tag/v1.2.0)

Some upstream tracker outputs and TrackEval workspaces remain in local
checkouts and are not committed. Existing releases provide raw outputs for
their tagged snapshots. The later CMC-on, GMC, first-half and
selective-extraction runs have committed summary evidence, but their raw
tracker outputs are not included in those release archives. A separate release
would be needed to distribute those outputs.
