"""Audit the article's citation keys against its bibliography.

Reports citations without a matching \\bibitem, bibliography entries that
are never cited, duplicate keys, and citations that first appear out of
bibliography order (IEEE style numbers references by first citation).

Usage:
    python scripts/reference_audit.py paper/TEIT2026_A04_OCSORT_Article.tex
"""

import re
import sys
from pathlib import Path


def main():
    tex = Path(sys.argv[1]).read_text(encoding="utf-8")
    cited = []
    for m in re.finditer(r"\\cite\{([^}]*)\}", tex):
        for key in m.group(1).split(","):
            cited.append(key.strip())
    bib = re.findall(r"\\bibitem\{([^}]*)\}", tex)

    first_seen = []
    for k in cited:
        if k not in first_seen:
            first_seen.append(k)

    missing = sorted(set(cited) - set(bib))
    uncited = [k for k in bib if k not in set(cited)]
    dup_cites = sorted({k for k in cited if cited.count(k) > 1})
    dup_bib = sorted({k for k in bib if bib.count(k) > 1})
    order_ok = first_seen == bib[:len(first_seen)]

    print(f"citations total={len(cited)} unique={len(set(cited))}")
    print(f"bibitems total={len(bib)} unique={len(set(bib))}")
    print(f"missing bibitem for cited key: {missing or 'none'}")
    print(f"uncited bibitems: {uncited or 'none'}")
    print(f"duplicate bib keys: {dup_bib or 'none'}")
    print(f"citation order matches bibliography order: {order_ok}")
    if not order_ok:
        for i, (f, b) in enumerate(zip(first_seen, bib)):
            if f != b:
                print(f"  first mismatch at position {i + 1}: first cited {f!r} vs bibitem {b!r}")
                break
    bad = bool(missing or uncited or dup_bib or not order_ok)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
