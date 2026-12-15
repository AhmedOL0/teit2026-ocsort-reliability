# Source snapshot

These files are the modified Deep-OC-SORT files used for the experiment. They
are kept flat, with the same paths as upstream, so the patch is easy to read.

The exact changes are in `../patches/ocsort_changes.diff`.

The entry point is `main.py`. The tracker changes are in
`trackers/integrated_ocsort_embedding/ocsort.py`. See `../docs/CODE_GUIDE.md`.

This is not a standalone package: the external YOLOX, ReID and TrackEval trees
and the model weights are not included.
