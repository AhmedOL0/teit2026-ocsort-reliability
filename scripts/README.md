# Scripts

- `summarize_alpha.py`, `coefficient_audit.py`: summarize activation and applied
  coefficient logs for primary matched-range runs.
- `collect_evidence.py`: writes checkpoint, cache and half-split GT hashes. Pass
  `--deep-ocsort` and `--trackeval` when those checkouts are not siblings.
- `make_figures.py`: builds the results figure from activation logs.
- `canonical_cache_hash.py`: computes a canonical detector-cache hash.
- `verify_gmc.py`, `compare_gmc_prefix.py`: validate cached affine transforms
  and compare candidate GMC methods against SIFT.
- `eval_matched.py`, `../src/eval_ocsort_mot20.py`: evaluate tracker outputs
  through TrackEval; see `docs/PROTOCOL.md` for split and CMC settings.
- `recovery_metric.py`: computes the exploratory overlap-event identity metric.
- `analyze_mot20_sequence_uncertainty.py`: extracts full-precision per-sequence
  metrics from TrackEval exports, verifies combined scores against the recorded
  primary table, computes paired bootstrap/leave-one-out summaries, and can
  hash the source MOT result files.
- `time_components.py`: records detector, embedding and tracker timing.
- `per_sequence_metrics.csv`: historical per-sequence metrics input. Current
  consolidated evidence tables are under `evidence/`.
