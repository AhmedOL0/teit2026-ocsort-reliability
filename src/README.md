# Source snapshot

These files are the modified Deep-OC-SORT files used for the experiment. They
are kept flat, with the same paths as upstream, so the patch is easy to read.

The exact changes are in `../patches/ocsort_changes.diff`.

The reliability math lives in
`trackers/integrated_ocsort_embedding/reliability.py`; `ocsort.py` calls those
helpers. Unused `pdb` imports and commented breakpoints from the upstream
snapshot were removed, and two bare `except` clauses in `kalmanfilter.py` were
changed to `except Exception`. These cleanups do not change the tracking logic.

This is not a standalone package: the external YOLOX, ReID and TrackEval trees
and the model weights are not included.
