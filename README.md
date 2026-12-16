# OC-SORT Appearance Update Study

TEIT 2026, Group G09: Ahmed Ouarrali, Mehdi Kadiri, Harib Achraf.

This repository studies appearance-template updates for OC-SORT. The current,
reviewed matched-range experiment and its evidence are maintained on the
[`matched-range-experiment` branch](https://github.com/AhmedOL0/teit2026-ocsort-reliability/tree/matched-range-experiment).
Use that branch for the latest [README and results](https://github.com/AhmedOL0/teit2026-ocsort-reliability/blob/matched-range-experiment/README.md),
[12-page article source](https://github.com/AhmedOL0/teit2026-ocsort-reliability/blob/matched-range-experiment/paper/TEIT2026_A04_OCSORT_Article.tex),
and [compiled PDF](https://github.com/AhmedOL0/teit2026-ocsort-reliability/blob/matched-range-experiment/paper/TEIT2026_A04_OCSORT_Article.pdf).

The primary comparison uses matched 0.85–0.99 update-gain ranges on the
second half of four MOT20 training sequences (4,463 frames):

| Variant | HOTA | AssA | MOTA | IDF1 | IDSW | Frag |
|---|---:|---:|---:|---:|---:|---:|
| OC-SORT baseline | 53.01 | 53.12 | 64.07 | 69.58 | 1159 | 7821 |
| Fixed-rate appearance | 53.52 | 54.05 | 64.11 | 70.28 | 1086 | 7782 |
| Matched score-only | 53.43 | 53.86 | 64.11 | 70.19 | 1084 | 7771 |
| Matched score + occlusion | 53.45 | 53.89 | 64.12 | 70.11 | 1076 | 7761 |
| Full (smoothing + staleness) | 53.46 | 53.90 | 64.12 | 70.13 | 1077 | 7761 |

The score-plus-occlusion update changes the coefficient on evaluated
detections, but its primary MOT20 result does not consistently beat the simpler
updates. DanceTrack is supplementary and uses a different detector and a
DanceTrack-trained SBS-S50 ReID model; its aggregate HOTA and IDF1 are each
+0.85 points over score-only, but the per-sequence effects vary and bootstrap
intervals span zero. See the branch article and its linked evidence for the
full interpretation and methods.

## Releases and experiment history

- [`v1.2.0`](https://github.com/AhmedOL0/teit2026-ocsort-reliability/releases/tag/v1.2.0) is a preserved release snapshot of the matched-range study.
- The `matched-range-experiment` branch contains subsequent CMC, validation, DanceTrack, recovery, efficiency and figure updates.
- [`v1.0.0`](https://github.com/AhmedOL0/teit2026-ocsort-reliability/releases/tag/v1.0.0) preserves the earlier unmatched-range experiment and its raw outputs. It is historical and should not be treated as the current results.

The repository includes scripts, protocols and compact evidence tables. Large
model checkpoints and benchmark images are external files; see the current
branch's licensing and source notes for details.
