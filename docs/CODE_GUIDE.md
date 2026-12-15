# Code guide

This is the quickest path through the code. The modified project is a patch on
public Deep-OC-SORT at commit `6bb51d027b137233f5c520b6fcc4f2ae387a6ba9`, not
a standalone package.

## Where the changes are

The full diff is in `patches/ocsort_changes.diff`. It touches three files:

| File | Change |
|---|---|
| `src/trackers/integrated_ocsort_embedding/ocsort.py` | Adds the fixed, score-only and reliability update modes, the occlusion ratio, the staleness factor and the activation log |
| `src/trackers/integrated_ocsort_embedding/reliability.py` | Pure helper functions for the score, occlusion, reliability and staleness math |
| `src/main.py` | Adds the `--update_mode`, `--alpha_min`, `--alpha_max` and `--log_alpha` flags and flushes logs at sequence boundaries |
| `src/trackers/integrated_ocsort_embedding/embedding.py` | Loads the OSNet checkpoint and reduces the embedding batch size to fit on the 8 GB GPU |

The other files in `src/` are upstream files kept for context. A few unused
debug imports and commented breakpoints were removed from the snapshot; the
functional changes are in the patch.

## Reading `ocsort.py`

Start with these functions and blocks:

- `reliability.py`: the pure math for the score, occlusion, gain and staleness
  terms. This file has unit tests in `tests/test_reliability.py`.
- `OCSort.update`: builds detections, drops detections below the tracker
  threshold, extracts embeddings, computes `dets_alpha`, updates tracks and
  calls `_log_alpha`.
- `OCSort._occlusion_ratio`: thin wrapper around
  `reliability.occlusion_ratio`.
- `OCSort._alpha_for_match`: applies the staleness factor when a track is
  matched again.
- `OCSort._log_alpha` and `dump_alpha_log`: write the per-frame summary to
  `alpha_log.csv`.

The update modes are selected with `--update_mode`:

- `fixed`: every matched detection gets the same gain.
- `score`: uses the score-only Deep OC-SORT rule.
- `reliability`: multiplies the score term by the occlusion and staleness
  terms.

The score term is normalized with the tracker threshold of 0.6. Only detections
above that threshold are passed to the appearance branch, so the score range is
`[0.6, 1]`.

## Reading `main.py`

`get_main_args` defines the three update modes and the gain bounds. The main
loop calls the detector, then `tracker.update`, and writes the results. The
tracker is reset between sequences, and `dump_alpha_log` saves the activation
log before that reset.

## Scripts

- `scripts/summarize_alpha.py`: builds the activation audit table.
- `scripts/collect_evidence.py`: collects the CSV evidence files.
- `scripts/make_figures.py`: builds the results figure.
- `scripts/canonical_cache_hash.py`: computes the canonical detector-cache hash.
- `scripts/per_sequence_metrics.csv`: per-sequence HOTA, AssA, MOTA, IDF1, IDSW
  and Frag values.

## Style notes

We kept the upstream code style and added comments only where the new logic
needs explanation. The code is deterministic when the detector cache is fixed.
