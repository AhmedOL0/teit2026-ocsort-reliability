# Source snapshot

These files are the Deep-OC-SORT files used for the experiment. They are kept
flat, with the same paths as upstream, so the patch is easy to read.

The exact changes are in `../patches/ocsort_changes.diff`.

The entry point is `main.py`. The tracker changes are in
`trackers/integrated_ocsort_embedding/ocsort.py`. The score, occlusion and gain
math is in `trackers/integrated_ocsort_embedding/reliability.py`. See
`../docs/CODE_GUIDE.md`.

The `--update_mode reliability` flag and the `reliability.py` filename are
historical. The executed variant uses detection score and current-frame
occlusion only. The staleness helper is called after the track update resets
`time_since_update`, so it evaluates to 1. See
`../docs/IMPLEMENTATION_AUDIT.md`.

Unused `pdb` imports and commented breakpoints from the upstream snapshot were
removed, and two bare `except` clauses in `kalmanfilter.py` were changed to
`except Exception`. These cleanups do not change the tracking logic.

This is not a standalone package: the external YOLOX, ReID and TrackEval trees
and the model weights are not included.
