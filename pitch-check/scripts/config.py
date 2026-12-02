"""Shared settings for the Pitch Check scripts. Mirrors references/rubric.md; change them together."""

STALE_DAYS = 180       # a pitch older than this is flagged as possibly out of date

# Always in this order (rubric.md).
DIMENSIONS = ["variant_view", "evidence", "return_math", "path_to_return",
              "counterargument", "downside", "small_cap_risks"]
NAMES = {
    "variant_view": "Variant view",
    "evidence": "Evidence",
    "return_math": "Return math",
    "path_to_return": "Path to return",
    "counterargument": "Counterargument",
    "downside": "Downside",
    "small_cap_risks": "Small-cap risks",
}
LEVELS = {0: "Missing", 1: "Mentioned", 2: "Partial", 3: "Complete"}
