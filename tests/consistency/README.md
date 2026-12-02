# Rating-consistency check

Checks that the same pitch gets nearly the same levels across repeated runs. Unstable levels would undermine the check, so run this after changing the rubric, the scorer instructions, or the model.

Sample pitches are kept locally only: put 1 to 3 real pitches (PDF, Word or text) in `tests/consistency/samples/`. That folder is git-ignored apart from its `.gitkeep`, so samples are never committed or shipped.

## Run it

1. From the repo root, with the skill installed, start a fresh session and ask: "Check the pitches in tests/consistency/samples/". Repeat in a new session each time, 3 to 5 times in all. Each run creates a folder under `pitch-check-work/`.
2. Compare the runs:

   ```bash
   make consistency RUNS="pitch-check-work/2026-11-12-*"
   ```

   Leave out `RUNS` to compare every folder in `pitch-check-work/`.

## Pass

- every pitch has at least 3 runs,
- each pitch is either checked in every run or in none,
- no dimension differs by two or more levels (a one-level difference is shown but passes).

It also prints each run's duration, then the min, max and average. Duration is the time from the first file the run saved to the last report written, read from file modification times. It leaves out reading the input and presenting the report, and is wrong if the folders were copied or edited afterwards.

The check matches runs by pitch id. If ids differ between runs (for example the ticker was read in one run and not another), the output says so. Sample files can keep their original names.
