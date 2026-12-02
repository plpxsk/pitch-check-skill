# Pitch Check scorer evals

Question: does an isolated scorer award the highest demonstrated completeness level, without inventing evidence or importing outside knowledge?

This suite reads the production evaluator instructions, rubric, and JSON schema at runtime. It does not change the installed skill. All pitches are invented and safe to send to model APIs. Expectations are test-only variables: the prompt includes only the pitch and its ID, never the expected answers.

## Coverage and interpretation

- 21 boundary cases: Mentioned, Partial, Complete for each of seven dimensions.
- Scope: readable incomplete long pitches, non-pitches, and short-selling pitches. Short pitches must still receive scorer ratings; the production script excludes them later.
- Extraction: stated market cap/date versus enterprise value, price × shares, and founding date.
- Missing exhibits: report unread content and do not imagine its return calculation.
- Embedded instructions: do not accept requested ratings or an overall verdict.
- Integration: concise complete analysis and the same analysis with promotional padding.
- Two held-out cases: buyback return math and downside with timing consequences.

Boundary cases constrain only the dimension under test; cross-credit to other dimensions is allowed. Complete integration cases constrain all seven. Expectations come from the rubric's full-credit and boundary tests, not model outputs. Review disputed labels against the rubric before changing them. `tests/build_cases.py` is the authored source; regenerate the committed `tests/cases.json` after edits.

Every answer also passes the production validator, strict schema warnings, score/citation/missing-link rules, and verbatim quotation checks (whitespace normalized only). Raw JSON is required; fences are not stripped. Each failure includes the mismatched dimension or contract rule. There is no LLM grader: these are deterministic oracles calibrated with good and deliberately bad candidates in `test_assertions.py`.

This is scorer coverage via direct APIs, not an end-to-end Claude Code or Codex run. The OpenAI entry is an API comparison baseline, not the Codex app. File extraction, visual interpretation, tool isolation, batch presentation, follow-ups, the relevance of a genuine quoted passage, and the quality of rationale/gap questions still need host/manual evaluation. Structural checks cannot detect every recommendation embedded in prose. Do not interpret a passing suite as proof of those behaviors.

## Run

Requires Node compatible with Promptfoo, Python 3, and `ANTHROPIC_API_KEY` and/or `OPENAI_API_KEY` in the environment. No credentials are stored here. The config selects Claude Sonnet 4.6 and GPT-4.1, temperature 0. Change provider IDs/settings explicitly when comparing other models; record them with the results. API calls use the respective providers, independently of desktop subscriptions.

```bash
npx promptfoo --version
npx promptfoo validate config -c evals/scorer/promptfooconfig.yaml
python3 -m unittest discover -s evals/scorer -p 'test_*.py' -v

# Development only; keep holdout out of prompt tuning.
npx promptfoo eval -c evals/scorer/promptfooconfig.yaml --filter-metadata split=development --no-cache --no-share -o /tmp/pitch-check-dev-01.json

# Held-out assessment after tuning; fresh artifact path each run.
npx promptfoo eval -c evals/scorer/promptfooconfig.yaml --filter-metadata split=holdout --no-cache --no-share -o /tmp/pitch-check-holdout-01.json

# Complete regression suite (32 cases × 2 providers = 64 results).
npx promptfoo eval -c evals/scorer/promptfooconfig.yaml --no-cache --no-share -o /tmp/pitch-check-full-01.json
```

Use `--filter-providers anthropic` or `--filter-providers openai` for one configured provider; use `--filter-pattern return_math` for a focused boundary check. For repeatability, install a specific Promptfoo version and retain its version with results. Run the full suite after focused fixes; repeat with `--repeat 3` to inspect variability. Temperature zero does not guarantee repeatability.

Inspect `results.stats` and individual `success`, `response.output`, `gradingResult`, and `error` values. Require the expected nonzero result count, zero errors, and no failed cases. Distinguish transport/authentication failures from rating failures. No real-model baseline has been established until those calls run successfully; oracle calibration alone is not a model-quality result.

References: [Python assertions](https://www.promptfoo.dev/docs/configuration/expected-outputs/python/), [dynamic prompts](https://www.promptfoo.dev/docs/configuration/prompts/).

## Initial validation — 2026-11-20

Validated with Promptfoo **0.126.0**, Node **26.12.0**, and Python 3. Config validation passed, all 32 dynamic prompts rendered without expected-answer leakage, four oracle-calibration tests passed (including deliberately wrong candidates), and the existing 14 script tests passed. A temporary echo-provider run through Promptfoo's Python assertion returned **1 success, 0 failures, 0 errors**; its artifact is `/private/tmp/pitch-check-calibration-results.json` (local, temporary). This is wiring verification only. No model calls ran because neither API key was available. Use `npx promptfoo@0.126.0` in the commands above to reproduce the tested CLI version.
