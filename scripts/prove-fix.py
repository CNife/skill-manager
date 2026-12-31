#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
PROVE_NA_RE = re.compile(r"Prove:[ \t]*N/A:[ \t]*(\S[^\r\n]*)")
ASSERT_FAILURE_RE = re.compile(r"assert(?:ion)? failed")
SUMMARY_KEYS = ("listed", "picked", "executed", "passed", "failed", "skipped", "refused")


def git_output(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def resolve_rev(root: Path, rev: str | None) -> str:
    candidates = [rev] if rev else ["main", "origin/main", "HEAD"]
    for candidate in candidates:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", "--quiet", f"{candidate}^{{commit}}"],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    raise SystemExit(f"cannot resolve base revision: {rev or 'main'}")


def is_test_source(path: str) -> bool:
    return path.startswith("src/") and path.endswith("_tests.blood")


def is_non_test_source(path: str) -> bool:
    return path.startswith("src/") and path.endswith(".blood") and not path.endswith("_tests.blood")


def changed_paths(root: Path, base: str) -> list[str]:
    raw = git_output(root, "diff", "--name-only", f"{base}...HEAD")
    return sorted(line.strip() for line in raw.splitlines() if line.strip())


def read_body(path: str | None, inline: str | None) -> str:
    if path:
        return Path(path).read_text(encoding="utf-8", errors="ignore")
    if inline:
        return inline
    return os.environ.get("PR_BODY", "")


def copy_workspace(root: Path, dest: Path) -> None:
    source = root / ".blood"
    if not source.exists():
        return
    copied = subprocess.run(
        ["cp", "-a", "--reflink=auto", str(source), str(dest / ".")],
        capture_output=True,
        text=True,
    )
    if copied.returncode == 0:
        return
    subprocess.run(
        ["cp", "-a", str(source), str(dest / ".")],
        check=True,
        capture_output=True,
        text=True,
    )


def materialize_head_sources(root: Path, workdir: Path) -> None:
    raw = git_output(
        root,
        "ls-tree",
        "-r",
        "--name-only",
        "HEAD",
        "--",
        "src",
        "package.blood",
        "package.lock",
    )
    for path in raw.splitlines():
        if not path:
            continue
        result = subprocess.run(
            ["git", "-C", str(root), "show", f"HEAD:{path}"],
            capture_output=True,
        )
        if result.returncode != 0:
            raise SystemExit(f"git show HEAD:{path} failed")
        target = workdir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(result.stdout)


def run_blood_test(workdir: Path, test_files: list[str]) -> tuple[int, str]:
    result = subprocess.run(
        ["blood", "test", *test_files],
        cwd=workdir,
        capture_output=True,
        text=True,
    )
    output = (result.stdout or "") + (result.stderr or "")
    return result.returncode, output


def summarize(output: str) -> dict[str, int]:
    summary: dict[str, int] = {}
    for key in SUMMARY_KEYS:
        match = re.search(rf"\b{key}=(\d+)", output)
        if match:
            summary[key] = int(match.group(1))
    return summary


def print_summary(label: str, summary: dict[str, int]) -> None:
    parts = [f"{key}={summary[key]}" for key in SUMMARY_KEYS if key in summary]
    print(f"{label}: {' '.join(parts) if parts else '<no summary>'}")


def restore_base_sources(root: Path, workdir: Path, base: str, sources: list[str]) -> None:
    for path in sources:
        target = workdir / path
        result = subprocess.run(
            ["git", "-C", str(root), "show", f"{base}:{path}"],
            capture_output=True,
        )
        if result.returncode != 0:
            if target.exists():
                target.unlink()
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(result.stdout)


def main() -> int:
    parser = argparse.ArgumentParser(description="Prove a fix by requiring regression tests to pass at HEAD and fail with the fix reverted")
    parser.add_argument("base_positional", nargs="?", help="Base revision (default: main)")
    parser.add_argument("--base", dest="base_opt", help="Base revision (default: main)")
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="Repository root")
    parser.add_argument("--body-file", help="File containing the PR body")
    parser.add_argument("--body", help="PR body text")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    base = resolve_rev(root, args.base_opt or args.base_positional)
    head = git_output(root, "rev-parse", "HEAD").strip()
    ancestor = git_output(root, "merge-base", base, "HEAD").strip() or base
    paths = changed_paths(root, ancestor)
    test_files = [path for path in paths if is_test_source(path)]
    sources = [path for path in paths if is_non_test_source(path)]

    print(f"prove-fix: base={ancestor} head={head}")
    print(f"sources: {sources!r}")
    print(f"tests: {test_files!r}")

    if not sources:
        print("result: nothing-to-prove")
        return 0

    body = read_body(args.body_file, args.body)
    na_match = PROVE_NA_RE.search(body)
    if na_match:
        print("result: prove-na")
        print(f"reason: {na_match.group(1).strip()}")
        return 0

    if not test_files:
        print("result: missing-regression-test")
        print("fix: 为改动的 src/*.blood 补充回归测试（src/*_tests.blood），或在 PR 正文写 `Prove: N/A: <原因>` 并附真实用户表面复现证据")
        return 1

    workdir = Path(tempfile.mkdtemp(prefix="prove-fix-"))
    try:
        copy_workspace(root, workdir)
        materialize_head_sources(root, workdir)

        head_code, head_output = run_blood_test(workdir, test_files)
        print_summary("step1-head", summarize(head_output))
        if head_code != 0:
            print("result: head-tests-failed")
            print(head_output.rstrip())
            return 1

        restore_base_sources(root, workdir, ancestor, sources)
        reverted_code, reverted_output = run_blood_test(workdir, test_files)
        print_summary("step2-reverted", summarize(reverted_output))
        if reverted_code == 0:
            print("result: not-proven")
            print("fix: 测试在还原修复后仍通过，补充能复现缺陷的回归断言")
            return 1
        if not ASSERT_FAILURE_RE.search(reverted_output):
            print("result: cannot-be-proven")
            print("reason: 还原源码后未出现真实测试断言失败（编译/加载错误或非断言运行时失败）")
            print(reverted_output.rstrip())
            return 1
        print("result: proven")
        return 0
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
