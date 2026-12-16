# Patched source snapshot

This directory contains the first-party Deep-OC-SORT source files referenced
by `../patches/ocsort_changes.diff`. The snapshot is synchronized to the
current tracker implementation used for the committed follow-up evidence.
The upstream base is Deep-OC-SORT commit
`6bb51d027b137233f5c520b6fcc4f2ae387a6ba9`.

Start with `main.py` and
`trackers/integrated_ocsort_embedding/ocsort.py`. Update, CMC, gallery,
selective-extraction and profiling behavior are described in
`../docs/CODE_GUIDE.md`. The `reliability` flag and module name are historical;
the current implementation captures staleness before the track update and
supports per-track occlusion smoothing.

This is not a standalone package. YOLOX, ReID, TrackEval, model weights and
benchmark images are external dependencies and are not included.
