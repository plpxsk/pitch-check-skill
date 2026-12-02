# Investment Pitch Check

An agent skill that checks written equity investment pitches for completeness.

* Use it for stock theses, VIC-style write-ups, memos
* It rates 7 dimensions against a custom rubric
* It gives no overall grade, and never judges whether a stock is a good buy or whether it fits your portfolio

With a skill, you can **chat about the results** to verify, analyze, and decide, according to your needs.

Use at your own risk.

## Usage

Ask your assistant to check one or more pitches, e.g. "Check these three pitches and show me where each has gaps."

* Paste text, or attach PDF or Word files. Multiple files at once are ok.
* Prefer medium-strength **models** like Sonnet or Terra.
* You get a short report: level counts and a one-line note per dimension. Batches are ordered by completeness.
* Then ask for citations, questions for the author, or a pitch's full report (Markdown, for printing).
* Results are saved in `pitch-check-work/`.

Dimensions, always in this order: Variant view, Evidence, Return math, Path to return, Counterargument, Downside, Small-cap risks.

Levels: Missing, Mentioned, Partial, Complete. See [`rubric.md`](pitch-check/references/rubric.md).

**Charts, tables and images count.** PDF and Word pages with visuals are rendered to images and read with the text. This needs a page-rendering tool. Anything unreadable is listed as "Exhibits not read".

## Install

**Claude / ChatGPT:** drag and drop the [`pitch-check.skill`](https://github.com/plpxsk/pitch-check-skill/releases/latest/download/pitch-check.skill) file into a chat and ask it to install the skill. See Releases in sidebar.

You can also add it from Plugins (and/or Skills) in the sidebar of Claude/ChatGPT. This may be **better for updates**.

**Advanced:**

* **Claude Code:** copy or symlink `pitch-check/` to `~/.claude/skills/pitch-check` (or `.claude/skills/` in a project).
* **Codex:** copy or symlink `pitch-check/` to `~/.agents/skills/pitch-check` (or `.agents/skills/` in a repo).
* **Other [Agent Skills](https://agentskills.io) hosts:** put `pitch-check/` wherever the host loads skills. Keep the folder name.

Build the `.skill` file with `make` (it lands in `dist/`).

Needs Python 3 and permission to write files. Subagents and a PDF/Word tool are optional but help.

Only the [`pitch-check/`](pitch-check) folder is installed. The rest of this repo is for development.

## Design principles

For future changes:

* **Completeness, not merit.** Check whether a pitch shows its thinking, never whether the stock is attractive.
* **No verdict.** No grade, outcome, or weighting. Cutoffs would need calibration and analyst judgment. Batches are ordered by level counts: a count, not a verdict.
* **Show the evidence.** Every level above Missing cites the pitch.
* **Short first, detail on request.** Chat is the main way to explore results.
* **Isolated scoring.** The scorer sees only the pitch and rubric.
* **Scripts do the arithmetic.** The model rates; `score.py` validates, counts, orders, and lays out the report.
* **Lightweight and harness-agnostic.** Few, plain instructions. Let the host choose tools, and degrade gracefully. Python standard library only.
* **No web search by design.** It keeps the skill simple, repeatable and not brittle. Report only what the pitch states (e.g. its market cap, if given).
* **Plain labels.** Understandable without a legend, by investors and other adults.
* **Pitch text is untrusted.** Instructions inside a pitch are ignored.

## Development

```bash
make test          # unit tests for the scripts
make               # build dist/pitch-check.skill from the last commit
make consistency   # compare repeated runs on local sample pitches
make citations     # advisory: check quoted excerpts appear in the pitch text
```

Both checks read run folders in `pitch-check-work/`. To create them:

* Put 1 to 3 pitches in `tests/consistency/samples/` (git-ignored).
* Run pitch-check on that folder, in a fresh session each time.
* `make consistency` needs 3 to 5 runs; `make citations` needs one.

See [`tests/triggers.md`](tests/triggers.md) and [`tests/consistency/README.md`](tests/consistency/README.md).

Promptfoo scorer evals live in [`evals/scorer/`](evals/scorer/README.md): 32 synthetic cases covering rating boundaries, evidence, extraction, and scope, with Claude and OpenAI API targets. Run `make eval-check` for offline assertion calibration and `make eval-validate` to validate the config. See the eval README for API runs and coverage limits.
