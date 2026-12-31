default:
    @just --list

version:
    bash scripts/gen-version.sh

setup-hooks:
    git config core.hooksPath .githooks

lint:
    blood check --all-errors
    @out="$(blood lint 2>&1)"; printf '%s\n' "$out" | grep 'warning lint' && exit 1 || true
    @dead="$(blood lint --dead 2>&1)"; rc=$?; if [ "$rc" -ne 0 ] && ! printf '%s\n' "$dead" | grep -q '^dead: '; then printf '%s\n' "$dead"; exit 1; fi; bad="$(printf '%s\n' "$dead" | grep -E '^  .*  src/' || true)"; if [ -n "$bad" ]; then printf '%s\n' "$bad"; exit 1; fi

test:
    blood test

build:
    mkdir -p dist
    blood build -o dist/skill-manager

release:
    mkdir -p dist
    blood build --release -o dist/skill-manager

check: lint test
    python3 scripts/repo-lint.py
    ael check --strict

test-plan *args:
    python3 scripts/test-plan.py {{args}}

prove-fix base="main":
    python3 scripts/prove-fix.py --base {{base}}
