# Scripts

- `summarize_alpha.py`: summarizes the activation logs in `../results/logs/`
  into the activation audit table.
- `collect_evidence.py`: writes checkpoint, cache and half-split GT hashes. Pass
  `--deep-ocsort` and `--trackeval` if those checkouts are not siblings of this
  repository.
- `make_figures.py`: builds the results figure from the activation logs and
  writes it to `../results/figures/`.
- `canonical_cache_hash.py`: computes the canonical hash of a detector cache.
  Pass the cache pickle as the only argument.
- `per_sequence_metrics.csv`: per-sequence metrics for the four variants.
