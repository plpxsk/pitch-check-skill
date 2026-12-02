#!/usr/bin/env python3
"""Citation spot check: do the scorer's quoted excerpts appear in the pitch text?

Advisory only. Not packaged into the skill, and it always exits 0: a miss is a
reason to look, not a failure. It is kept apart from the consistency check
because it needs only one run, and some excerpts legitimately will not match
(text read from a page image, a table the extraction mangled).

Matching is fuzzy: case, punctuation and spacing are ignored, and a close
match (RATIO or better) counts, so small slips like a dropped word still pass.

Usage: citations.py RUN_DIR [RUN_DIR ...]
Each RUN_DIR is a pitch-check-work/<timestamp>/ folder: results/*.json are
checked against <pitch_id>/pitch.txt.
"""
import difflib
import glob
import json
import os
import re
import sys

RATIO = 0.85


def words(text):
    return re.sub(r"[^\w$%.]+", " ", str(text).lower()).split()


def found(excerpt, pitch_text, ratio=RATIO):
    """True if the excerpt appears in the pitch text, allowing small differences."""
    ex, doc = words(excerpt), words(pitch_text)
    if not ex:
        return True
    n = len(ex)
    if " ".join(ex) in " ".join(doc):
        return True
    target = " ".join(ex)
    for i in range(max(len(doc) - n + 1, 1)):
        m = difflib.SequenceMatcher(None, target, " ".join(doc[i:i + n]))
        if m.real_quick_ratio() >= ratio and m.quick_ratio() >= ratio and m.ratio() >= ratio:
            return True
    return False


def unmatched(data, pitch_text):
    """Excerpts cited by a scored pitch that are not found in its text."""
    return [c["excerpt"] for d in data["scores"].values() for c in d.get("citations") or []
            if not found(c["excerpt"], pitch_text)]


def main(run_dirs):
    total = misses = 0
    for run in run_dirs:
        for path in sorted(glob.glob(os.path.join(run, "results", "*.json"))):
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                pid = data["pitch_id"]
                with open(os.path.join(run, pid, "pitch.txt"), encoding="utf-8") as f:
                    text = f.read()
                cited = sum(len(d.get("citations") or []) for d in data["scores"].values())
                bad = unmatched(data, text)
            except (OSError, ValueError, KeyError, AttributeError, TypeError) as e:
                print(f"skip {path}: {type(e).__name__}: {e}")
                continue
            total += cited
            misses += len(bad)
            for x in bad:
                print(f"{pid}: not found in pitch.txt (may be from an image): {' '.join(x.split())[:80]!r}")
    if not total:
        print("No results. Run pitch-check on tests/consistency/samples/ to create runs in pitch-check-work/.")
    print(f"\n{total - misses} of {total} cited excerpts found; "
          f"{misses} to look at. Advisory only, not a failure.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main([d for d in sys.argv[1:] if os.path.isdir(d)]))
