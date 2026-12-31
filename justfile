default:
    @just --list

version:
    bash scripts/gen-version.sh

setup-hooks:
    git config core.hooksPath .githooks

lint:
    blood check --all-errors
    @out="$(blood lint 2>&1)"; printf '%s\n' "$out" | grep 'warning lint' && exit 1 || true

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
