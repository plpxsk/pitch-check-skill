#!/usr/bin/env python3
"""Rating-consistency check: do repeated runs on the same pitch agree?

Not packaged into the skill. See README.md in this folder for how to produce the runs.

Usage: check.py RUN_DIR [RUN_DIR ...]
Each RUN_DIR is a pitch-check-work/<timestamp>/ folder; results are read from RUN_DIR/results/*.json
and grouped by pitch_id across runs.

Fails (exit 1) when a pitch has fewer than MIN_RUNS runs, it is checked in some runs and not others,
or any dimension's level differs by two or more levels. One-level differences are reported but pass.
Exit 2 when there is nothing to check (no samples or no results).

Also prints each run's duration and the min, max and average: the time from the first file the run
saved (usually pitch.txt) to the last (the reports), taken from file modification times. It leaves
out reading the input before the first save and presenting the report after the last.
"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pitch-check", "scripts"))
import score  # noqa: E402
from config import DIMENSIONS, LEVELS, NAMES  # noqa: E402

SAMPLES = os.path.join(HERE, "samples")
MIN_RUNS = 3


def duration(run):
    """Seconds from the first to the last file written in the run folder, or None."""
    times = [os.path.getmtime(os.path.join(d, f)) for d, _, fs in os.walk(run) for f in fs]
    return max(times) - min(times) if len(times) > 1 else None


def fmt(seconds):
    m, s = divmod(round(seconds), 60)
    return f"{m}m {s:02d}s"


def timing(run_dirs):
    """Lines reporting each run's duration and min, max, average."""
    lines, secs = ["Run time (first file saved to last report written):"], []
    for run in run_dirs:
        d = duration(run)
        name = os.path.basename(os.path.normpath(run))
        lines.append(f"  {name}: {fmt(d) if d is not None else 'unknown'}")
        if d is not None:
            secs.append(d)
    if secs:
        lines.append(f"  min {fmt(min(secs))} · max {fmt(max(secs))} · avg {fmt(sum(secs) / len(secs))}"
                     f" ({len(secs)} run(s))")
    return lines


def main(run_dirs):
    samples = [f for f in os.listdir(SAMPLES) if not f.startswith(".")] if os.path.isdir(SAMPLES) else []
    if not samples:
        print(f"No sample pitches in {os.path.relpath(SAMPLES)}. Add 1-3 pitches there first (see README.md).")
        return 2

    by_pitch = {}  # pitch_id -> [(run, summary, levels or None)]
    problems = []
    for run in run_dirs:
        files = sorted(glob.glob(os.path.join(run, "results", "*.json")))
        if not files:
            print(f"skip {run}: no results/*.json")
            continue
        loaded, failed = score.load(files)
        problems += [f"{f['file']}: could not score ({f['error']})" for f in failed]
        for _, data, _ in loaded:
            c = score.assess(data)
            status = score.report.summary(c) if c["checked"] else f"not checked ({c['reason']})"
            by_pitch.setdefault(data["pitch_id"], []).append((os.path.basename(os.path.normpath(run)),
                                                              status, c["levels"]))
    if not by_pitch:
        print("No results. Run pitch-check on tests/consistency/samples/ 3+ times (fresh session each) "
              "to create runs in pitch-check-work/.")
        return 2

    print(f"{len(samples)} sample file(s), {len(by_pitch)} pitch id(s) across {len(run_dirs)} run folder(s)\n")
    if len(by_pitch) != len(samples):
        print("note: pitch ids do not match the number of samples; ids may differ between runs.\n")

    for pid, rows in sorted(by_pitch.items()):
        print(f"{pid}: {len(rows)} run(s)")
        for run, status, _ in rows:
            print(f"  {run}: {status}")
        if len(rows) < MIN_RUNS:
            problems.append(f"{pid}: only {len(rows)} run(s), need {MIN_RUNS}")
        if len({s is None for _, _, s in rows}) > 1:
            problems.append(f"{pid}: checked in some runs but not others")
        rated = [s for _, _, s in rows if s]
        for k in DIMENSIONS:
            levels = [s[k] for s in rated]
            if levels and max(levels) != min(levels):
                spread = max(levels) - min(levels)
                print(f"  {NAMES[k]}: {', '.join(LEVELS[v] for v in levels)}"
                      f"{'  <- two or more levels apart' if spread >= 2 else ''}")
                if spread >= 2:
                    problems.append(f"{pid}: {NAMES[k]} varies by {spread} levels")

    print()
    if problems:
        print("FAIL")
        for p in problems:
            print(f"- {p}")
    else:
        print("PASS: no dimension varies by more than one level.")
    print("\n" + "\n".join(timing(run_dirs)))
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    dirs = [d for d in sys.argv[1:] if os.path.isdir(d)]
    sys.exit(main(dirs))
