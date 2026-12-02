# Build a .skill file from the last commit (uncommitted changes are NOT included).
#   make              -> dist/pitch-check.skill
#   make list         -> show what's inside the built file
#   make test         -> unit tests for the scripts
#   make consistency  -> compare repeated runs on tests/consistency/samples (see tests/consistency/README.md)
#   make citations   -> advisory: check that quoted excerpts appear in the pitch text (RUNS=...)
#   make clean        -> remove dist/

# The skill lives in its own folder; its name must match the "name:" line in SKILL.md
SKILL_DIR := pitch-check
NAME := $(shell sed -n 's/^name:[[:space:]]*//p' $(SKILL_DIR)/SKILL.md | head -1)
DIST := dist
OUT  := $(DIST)/$(NAME).skill
RUNS ?= pitch-check-work/*

.PHONY: build list clean test consistency citations
.DEFAULT_GOAL := build

build:
	@test "$(NAME)" = "$(SKILL_DIR)" || { echo "error: name '$(NAME)' in SKILL.md must match folder '$(SKILL_DIR)'"; exit 1; }
	@if git status --porcelain -- $(SKILL_DIR) | grep -q .; then echo "warning: uncommitted or untracked changes in skill files are not included"; fi
	@mkdir -p $(DIST)
	git archive --format=zip --prefix=$(NAME)/ -o $(OUT) HEAD:$(SKILL_DIR)
	@echo "Built $(OUT) from $$(git rev-parse --short HEAD)"

list: build
	@unzip -l $(OUT)

test:
	python3 -m unittest discover -s tests -v

consistency:
	python3 tests/consistency/check.py $(RUNS)

citations:
	python3 tests/citations.py $(RUNS)

clean:
	rm -rf $(DIST)

.PHONY: eval-check eval-validate eval

eval-check:
	python3 -m unittest discover -s evals/scorer -p 'test_*.py' -v

eval-validate:
	npx promptfoo validate config -c evals/scorer/promptfooconfig.yaml

# Sends synthetic pitches to both configured API providers; keys must be in the environment.
eval:
	npx promptfoo eval -c evals/scorer/promptfooconfig.yaml --no-cache --no-share
