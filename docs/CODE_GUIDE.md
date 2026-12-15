# Code guide

This is the quickest path through the code. The project is a patch on public
Deep-OC-SORT at commit `6bb51d027b137233f5c520b6fcc4f2ae387a6ba9`, not a
standalone package.

## Provenance

- Tag `v1.0.0` (commit `3231fed`) is the source snapshot associated with the
  reported results.
- Current `main` includes a behavior-preserving cleanup and test pass. It was
  not used to generate the reported numbers.
- The flag name `reliability` and the filename `reliability.py` are historical.
  The executed variant uses score and current-frame occlusion only.

## Where the changes are

The full diff against upstream is in `patches/ocsort_changes.diff`.

| File | Change |
|---|---|
| `src/trackers/integrated_ocsort_embedding/ocsort.py` | Adds the fixed, score-only and score-plus-occlusion modes, the occlusion ratio and the activation log |
| `src/trackers/integrated_ocsort_embedding/reliability.py` | Pure helpers for score, occlusion, gain and the historical staleness helper |
| `src/main.py` | Adds the `--update_mode`, `--alpha_min`, `--alpha_max` and `--log_alpha` flags and flushes logs at sequence boundaries |
| `src/trackers/integrated_ocsort_embedding/embedding.py` | Loads the OSNet checkpoint and reduces the embedding batch size to fit on the 8 GB GPU |
| `src/eval_ocsort_mot20.py` | Copies outputs into TrackEval and writes evaluation logs |

A few unused debug imports and commented breakpoints from the upstream files
were removed from the snapshot.

## Reading `ocsort.py`

Start with these functions and blocks:

- `reliability.py`: pure math for the score, occlusion and gain terms. The
  `match_alpha` helper contains the intended staleness factor, but the tracker
  calls it after `time_since_update` has been reset to zero, so the factor is
  always one. See `IMPLEMENTATION_AUDIT.md`.
- `OCSort.update`: builds detections, drops detections below the tracker
  threshold, extracts embeddings, computes `dets_alpha`, updates tracks and
  calls `_log_alpha`.
- `OCSort._occlusion_ratio`: thin wrapper around
  `reliability.occlusion_ratio`. The ratio uses the current frame only. A box
  counts as potentially in front when its bottom edge lies lower in the image
  and its area is at least half as large; the summed intersection areas over
  that box's area give the ratio, clipped to `[0, 1]`. No IoU is computed.
- `association.py` `associate`: with `--grid_off`, the appearance term is the
  cosine similarity `det_embs @ trk_embs.T`. The Hungarian assignment
  maximises IoU plus velocity-direction affinity plus the similarity times
  its effective weight. Already-unique IoU matches skip appearance. The
  appearance runs keep the base weight 0.75 and leave the adaptive weighting
  (`compute_aw_new_metric`, `--aw_param` 0.5) enabled; the baseline disables
  both with `--emb_off --aw_off`.
- `OCSort._log_alpha` and `dump_alpha_log`: write the per-frame summary to
  `alpha_log.csv`.

The update modes are selected with `--update_mode`:

- `fixed`: every matched detection gets the same gain.
- `score`: uses the score-only Deep OC-SORT rule.
- `reliability`: historical flag name; computes the gain from score and
  current-frame occlusion.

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
