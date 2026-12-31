#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FEATURES_DIR = ".agents/skills/verify-skill-manager/features"

ALL_TEST_IDS = [
    "board_tests",
    "board_ui_tests",
    "cli_parse_tests",
    "commands_tests",
    "links_tests",
    "render_tests",
    "scanner_tests",
    "sources_tests",
    "toon_tests",
]
TEST_NAMESPACE = {
    "board_tests": "skill_manager.board",
    "board_ui_tests": "skill_manager.board_ui",
    "cli_parse_tests": "skill_manager.cli_parse",
    "commands_tests": "skill_manager.commands",
    "links_tests": "skill_manager.links",
    "render_tests": "skill_manager.render",
    "scanner_tests": "skill_manager.scanner",
    "sources_tests": "skill_manager.sources",
    "toon_tests": "skill_manager.toon",
}

ALL_FEATURES = [
    f"{FEATURES_DIR}/dual-scope-and-doctor.md",
    f"{FEATURES_DIR}/enable-and-disable.md",
    f"{FEATURES_DIR}/skill-board.md",
    f"{FEATURES_DIR}/source-management.md",
    f"{FEATURES_DIR}/sync-and-links.md",
]

SOURCE_TESTS = {
    "src/sources.blood": ["sources_tests"],
    "src/scanner.blood": ["scanner_tests"],
    "src/links.blood": ["links_tests"],
    "src/board.blood": ["board_tests"],
    "src/board_ui.blood": ["board_ui_tests"],
    "src/style.blood": ["render_tests", "board_ui_tests"],
    "src/render.blood": ["render_tests", "board_ui_tests"],
    "src/cli_parse.blood": ["cli_parse_tests"],
    "src/toon.blood": ["toon_tests"],
    "src/config.blood": ALL_TEST_IDS,
    "src/paths.blood": ALL_TEST_IDS,
    "src/results.blood": ALL_TEST_IDS,
    "src/commands.blood": ALL_TEST_IDS,
    "src/main.blood": ALL_TEST_IDS,
    "package.blood": ALL_TEST_IDS,
}

SOURCE_FEATURES = {
    "src/sources.blood": [
        f"{FEATURES_DIR}/source-management.md",
        f"{FEATURES_DIR}/sync-and-links.md",
    ],
    "src/scanner.blood": [
        f"{FEATURES_DIR}/source-management.md",
        f"{FEATURES_DIR}/enable-and-disable.md",
    ],
    "src/links.blood": [f"{FEATURES_DIR}/sync-and-links.md"],
    "src/board.blood": [
        f"{FEATURES_DIR}/skill-board.md",
        f"{FEATURES_DIR}/dual-scope-and-doctor.md",
    ],
    "src/board_ui.blood": [f"{FEATURES_DIR}/skill-board.md"],
    "src/style.blood": [f"{FEATURES_DIR}/skill-board.md"],
    "src/render.blood": [
        f"{FEATURES_DIR}/skill-board.md",
        f"{FEATURES_DIR}/sync-and-links.md",
        f"{FEATURES_DIR}/dual-scope-and-doctor.md",
    ],
    "src/cli_parse.blood": [
        f"{FEATURES_DIR}/enable-and-disable.md",
        f"{FEATURES_DIR}/skill-board.md",
    ],
    "src/toon.blood": ALL_FEATURES,
    "src/config.blood": [
        f"{FEATURES_DIR}/dual-scope-and-doctor.md",
        f"{FEATURES_DIR}/sync-and-links.md",
    ],
    "src/paths.blood": [
        f"{FEATURES_DIR}/dual-scope-and-doctor.md",
        f"{FEATURES_DIR}/sync-and-links.md",
    ],
    "src/results.blood": ALL_FEATURES,
    "src/commands.blood": ALL_FEATURES,
    "src/main.blood": ALL_FEATURES,
    "package.blood": ALL_FEATURES,
}

RECIPE_SOURCES = {
    "src/sources.blood": ["sync-github-live"],
    "src/links.blood": ["sync-github-live"],
    "src/commands.blood": ["sync-github-live"],
}


def git_output(*args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(ROOT), *args],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def resolve_base(explicit: str | None) -> str:
    if explicit:
        return explicit
    for candidate in ("main", "origin/main", "HEAD"):
        result = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "--verify", "--quiet", f"{candidate}^{{commit}}"],
            capture_output=True,
        )
        if result.returncode == 0:
            return candidate
    raise SystemExit("cannot resolve base revision; pass --base <rev>")


def changed_files(base: str) -> list[str]:
    paths: set[str] = set()
    committed = git_output("diff", "--name-only", f"{base}...HEAD")
    current = git_output("diff", "--name-only", "HEAD")
    untracked = git_output("ls-files", "--others", "--exclude-standard")
    for block in (committed, current, untracked):
        paths.update(line.strip() for line in block.splitlines() if line.strip())
    return sorted(paths)


def test_id_for_test_file(path: str) -> str | None:
    if not path.startswith("src/") or not path.endswith("_tests.blood"):
        return None
    stem = Path(path).name[: -len("_tests.blood")]
    test_id = f"{stem}_tests"
    return test_id if test_id in TEST_NAMESPACE else None


def route(files: list[str]):
    tests: list[str] = []
    features: list[str] = []
    recipes: list[str] = []
    checks: list[tuple[str, str]] = [("repo-lint", "python3 scripts/repo-lint.py")]

    def add_test(test_id: str) -> None:
        if test_id not in tests:
            tests.append(test_id)

    def add_feature(feature: str) -> None:
        if feature not in features:
            features.append(feature)

    def add_recipe(recipe: str) -> None:
        if recipe not in recipes:
            recipes.append(recipe)

    src_touched = False
    ael_touched = False
    for path in files:
        if path.startswith("src/") or path in {"package.blood", "package.lock"}:
            src_touched = True
        if path.startswith(".ael/") or path.startswith("src/") or path == "package.blood":
            ael_touched = True

        test_id = test_id_for_test_file(path)
        if test_id is not None:
            add_test(test_id)
            stem = path[: -len("_tests.blood")] + ".blood"
            for feature in SOURCE_FEATURES.get(stem, []):
                add_feature(feature)
            continue

        if path in SOURCE_TESTS:
            for item in SOURCE_TESTS[path]:
                add_test(item)
            for feature in SOURCE_FEATURES.get(path, []):
                add_feature(feature)
            for recipe in RECIPE_SOURCES.get(path, []):
                add_recipe(recipe)
            continue

        if path.startswith("src/") and path.endswith(".blood"):
            for item in ALL_TEST_IDS:
                add_test(item)
            for feature in ALL_FEATURES:
                add_feature(feature)
            continue

        if path.startswith(f"{FEATURES_DIR}/") and path.endswith(".md") and path != f"{FEATURES_DIR}/README.md":
            add_feature(path)

    if src_touched:
        checks.append(("blood-check", "blood check --all-errors"))
    if ael_touched:
        checks.append(("ael-check", "ael check --strict"))
    return tests, features, recipes, checks


def commit_sha() -> str:
    return git_output("rev-parse", "HEAD").strip()


def print_plan(base: str, files: list[str], tests, features, recipes, checks) -> None:
    print(f"base: {base}")
    print(f"commit: {commit_sha()}")
    print(f"changed: {len(files)}")
    for path in files:
        print(f"  {path}")
    print(f"tests: {tests!r}")
    for test_id in tests:
        print(f"  {test_id}: blood test {TEST_NAMESPACE[test_id]}")
    print(f"features: {features!r}")
    print(f"recipes: {recipes!r}")
    print("checks:")
    for _name, command in checks:
        print(f"  {command}")


def run_command(argv: list[str]) -> tuple[int, str]:
    result = subprocess.run(
        argv,
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    output = (result.stdout or "") + (result.stderr or "")
    return result.returncode, output


def summarize_blood(output: str) -> dict[str, int]:
    summary: dict[str, int] = {}
    for key in ("listed", "picked", "executed", "passed", "failed", "skipped", "refused"):
        match = re.search(rf"\b{key}=(\d+)", output)
        if match:
            summary[key] = int(match.group(1))
    return summary


def run_plan(test_ids, checks) -> int:
    sha = commit_sha()
    failed = False
    print("EVIDENCE")
    print(f"commit: {sha}")

    commands: list[tuple[list[str], bool]] = []
    for _name, command in checks:
        commands.append((command.split(), False))
    if test_ids:
        namespaces = [TEST_NAMESPACE[test_id] for test_id in test_ids]
        commands.append((["blood", "test", *namespaces], True))

    for argv, is_blood_test in commands:
        code, output = run_command(argv)
        print(f"command: {' '.join(argv)}")
        print(f"exit_code: {code}")
        if is_blood_test:
            summary = summarize_blood(output)
            for key in ("listed", "picked", "executed", "passed", "failed", "skipped", "refused"):
                if key in summary:
                    print(f"{key}: {summary[key]}")
        else:
            print(output.strip().splitlines()[-1] if output.strip() else "output: <empty>")
        if code != 0:
            failed = True
            print("--- output ---")
            print(output.rstrip())
            print("--- end output ---")
    print(f"result: {'FAIL' if failed else 'PASS'}")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Route required Blood tests and verification checks from changed paths")
    parser.add_argument("base_positional", nargs="?", help="Base revision (default: main)")
    parser.add_argument("--base", dest="base_opt", help="Base revision (default: main)")
    parser.add_argument("--run", action="store_true", help="Run routed checks and Blood test targets")
    args = parser.parse_args()

    base_arg = args.base_opt or args.base_positional
    base = resolve_base(base_arg)
    files = changed_files(base)
    tests, features, recipes, checks = route(files)
    print_plan(base, files, tests, features, recipes, checks)
    if not args.run:
        return 0
    return run_plan(tests, checks)


if __name__ == "__main__":
    raise SystemExit(main())
