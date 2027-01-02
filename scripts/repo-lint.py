#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]

AGENTS_LIMITS = {
    "AGENTS.md": 100,
    "src/AGENTS.md": 80,
    "REVIEW.md": 60,
}
HUMAN_DOC_PATHS = {"README.md", "LICENSE"}
DOCS_MAX_LINES = 500
REQUIRED_AGENTS_INDEX = [
    "GLOSSARY.md",
    ".ael/",
    "REVIEW.md",
    "docs/guides/verification.md",
    "docs/guides/repo-guards.md",
    "docs/agents/domain.md",
    "docs/agents/issue-tracker.md",
    "docs/agents/triage-labels.md",
    ".agents/skills/verify-skill-manager/SKILL.md",
]
FEATURE_HEADINGS = [
    "Sub-features",
    "How to get to it (user POV)",
    "Driving it with control-skill-manager",
    "Gotchas",
]
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
FIXED_SLEEP_RE = re.compile(r"(?<![\w.-])sleep\s+(?:\d|\$)")
UNICODE_CONTROL_RE = re.compile(
    r"[\u061c\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]"
)
MARKER_RE = re.compile(r"\b(?:TODO|FIXME|HACK)\b")
TOOLCHAIN_RES = [
    re.compile(r"pyproject\.toml"),
    re.compile(r"\buv\s+run\b"),
    re.compile(r"\bpytest\b"),
    re.compile(r"e2e-happy-path"),
    re.compile(r"skill-manager-e2e-fixture"),
]
HARDCODED_ANSI_RE = re.compile(
    r"\\u\{1[bB]\}|\\x1[bB]|\\033|\\e\[|\x1b|paint\s*\([^)]*,\s*\"[0-9]+(?:;[0-9]+)*\""
)
NO_COMPAT_EXEMPT = {
    "AGENTS.md",
    "REVIEW.md",
    "docs/guides/repo-guards.md",
    "scripts/repo-lint.py",
}
SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".jks")
SECRET_NAMES = {"id_rsa", "id_dsa", "id_ecdsa", "id_ed25519"}


def git_output(*args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(ROOT), *args],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def repo_files(staged: bool) -> list[str]:
    if staged:
        raw = git_output("ls-files", "-z")
        return sorted(p for p in raw.split("\0") if p)
    raw = git_output("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    return sorted(
        p for p in raw.split("\0") if p and (ROOT / p).is_file() and not (ROOT / p).is_symlink()
    )


def staged_changed_files() -> list[str]:
    raw = git_output("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    return sorted(p for p in raw.split("\0") if p)


def staged_paths_with_deletes() -> list[str]:
    raw = git_output("diff", "--cached", "--name-only", "--no-renames", "-z")
    return sorted(p for p in raw.split("\0") if p)


def ref_exists(ref: str) -> bool:
    result = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"],
        capture_output=True,
    )
    return result.returncode == 0


def current_feature_branch() -> str | None:
    result = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    branch = result.stdout.strip()
    if not branch or branch in {"HEAD", "main"}:
        return None
    return branch


def default_base_ref() -> str | None:
    for ref in ("origin/main", "main"):
        if ref_exists(ref):
            return ref
    return None


def range_changed_paths(base: str) -> list[str]:
    raw = git_output("diff", "--name-only", "--no-renames", "-z", f"{base}...HEAD")
    return sorted(p for p in raw.split("\0") if p)


def split_human_docs(paths: list[str]) -> tuple[list[str], list[str]]:
    human = sorted(p for p in paths if p in HUMAN_DOC_PATHS)
    other = sorted(p for p in paths if p not in HUMAN_DOC_PATHS)
    return human, other


def staged_added_lines(path: str) -> list[tuple[int, str]]:
    patch = git_output("diff", "--cached", "--unified=0", "--no-color", "--", path)
    added: list[tuple[int, str]] = []
    lineno = 0
    for raw in patch.splitlines():
        if raw.startswith("@@"):
            match = re.search(r"\+(\d+)(?:,\d+)?", raw)
            if match:
                lineno = int(match.group(1))
            continue
        if raw.startswith("+++") or raw.startswith("---") or raw.startswith("\\"):
            continue
        if raw.startswith("+"):
            added.append((lineno, raw[1:]))
            lineno += 1
        elif not raw.startswith("-"):
            lineno += 1
    return added


def iter_lines(paths: list[str], staged: bool):
    for path in paths:
        if staged:
            for lineno, line in staged_added_lines(path):
                yield path, lineno, line
            continue
        file_path = ROOT / path
        data = file_path.read_bytes()
        if b"\0" in data:
            continue
        for lineno, line in enumerate(
            data.decode("utf-8", errors="ignore").splitlines(), start=1
        ):
            yield path, lineno, line


def read_text(path: str, staged: bool) -> str:
    if staged:
        result = subprocess.run(
            ["git", "-C", str(ROOT), "show", f":{path}"],
            capture_output=True,
        )
        if result.returncode != 0:
            return ""
        return result.stdout.decode("utf-8", errors="ignore")
    file_path = ROOT / path
    if not file_path.is_file():
        return ""
    return file_path.read_text(encoding="utf-8", errors="ignore")


def read_lines(path: str, staged: bool) -> list[str]:
    return read_text(path, staged).splitlines()


def repo_path_exists(path: str, file_set: set[str], staged: bool) -> bool:
    if path in file_set:
        return True
    prefix = path.rstrip("/") + "/"
    if any(item.startswith(prefix) for item in file_set):
        return True
    if staged:
        return False
    return (ROOT / path).exists()


def add_violation(
    violations: list[tuple[str, int, str, str, str]],
    path: str,
    line: int,
    rule: str,
    message: str,
    fix: str,
) -> None:
    violations.append((path, line, rule, message, fix))


def check_agents_size(
    files: list[str],
    staged: bool,
    violations: list[tuple[str, int, str, str, str]],
) -> None:
    file_set = set(files)
    for rel, limit in AGENTS_LIMITS.items():
        if rel not in file_set:
            add_violation(
                violations,
                rel,
                1,
                "agents-size",
                f"缺少必需文件 {rel}",
                f"git checkout HEAD -- {rel}",
            )
            continue
        count = len(read_lines(rel, staged))
        if count > limit:
            add_violation(
                violations,
                rel,
                limit + 1,
                "agents-size",
                f"{rel} 当前 {count} 行，超过上限 {limit} 行",
                f"sed -i '{limit + 1},$d' {rel}",
            )


def check_no_claude_md(
    files: list[str], violations: list[tuple[str, int, str, str, str]]
) -> None:
    for path in files:
        if Path(path).name == "CLAUDE.md":
            add_violation(
                violations,
                path,
                1,
                "no-claude-md",
                "仓库内禁止出现 CLAUDE.md",
                f"git rm {path}",
            )


def check_docs_frontmatter(
    files: list[str],
    staged: bool,
    violations: list[tuple[str, int, str, str, str]],
) -> None:
    for path in files:
        if not path.startswith("docs/") or not path.endswith(".md"):
            continue
        lines = read_lines(path, staged)
        has_frontmatter = (
            len(lines) >= 3
            and lines[0].strip() == "---"
            and lines[1].startswith("description:")
            and bool(lines[1][len("description:") :].strip())
            and lines[2].strip() == "---"
        )
        if not has_frontmatter:
            add_violation(
                violations,
                path,
                1,
                "docs-frontmatter",
                "docs/ 下 Markdown 必须以三行 frontmatter（--- / description: <摘要> / ---）开头",
                f"printf -- '---\\ndescription: <摘要>\\n---\\n' | cat - {path} > {path}.new && mv {path}.new {path}",
            )
        if len(lines) > DOCS_MAX_LINES:
            add_violation(
                violations,
                path,
                DOCS_MAX_LINES + 1,
                "docs-frontmatter",
                f"{path} 当前 {len(lines)} 行，超过上限 {DOCS_MAX_LINES} 行",
                f"sed -i '{DOCS_MAX_LINES + 1},$d' {path}",
            )


def markdown_link_targets(lines: list[str]):
    fence: str | None = None
    for lineno, line in enumerate(lines, start=1):
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            marker = stripped[:3]
            if fence is None:
                fence = marker
            elif fence == marker:
                fence = None
            continue
        if fence is not None:
            continue
        visible = INLINE_CODE_RE.sub("", line)
        for match in LINK_RE.finditer(visible):
            raw = match.group(1).strip()
            if not raw:
                continue
            target = raw.split()[0]
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1]
            yield lineno, target


def check_docs_links_and_root_index(
    files: list[str],
    staged: bool,
    violations: list[tuple[str, int, str, str, str]],
) -> None:
    file_set = set(files)
    link_files = [
        path
        for path in files
        if path in {"AGENTS.md", "REVIEW.md", "GLOSSARY.md"}
        or (path.startswith("docs/") and path.endswith(".md"))
        or (path.startswith(".agents/skills/") and path.endswith(".md"))
    ]
    for path in link_files:
        lines = read_lines(path, staged)
        for lineno, target in markdown_link_targets(lines):
            if not target or target.startswith("#") or target.startswith("/"):
                continue
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                continue
            link_path = unquote(target.split("#", 1)[0])
            if not link_path:
                continue
            resolved_rel = os.path.normpath(
                str((Path(path).parent / link_path).as_posix())
            ).replace(os.sep, "/")
            if resolved_rel.startswith("../") or resolved_rel == "..":
                resolved_rel = str(((ROOT / path).parent / link_path).resolve())
            if repo_path_exists(resolved_rel, file_set, staged):
                continue
            display = resolved_rel
            fix_cmd = f"mkdir -p {display}" if link_path.endswith("/") else f"touch {display}"
            add_violation(
                violations,
                path,
                lineno,
                "docs-links",
                f"相对链接无效: {target}",
                fix_cmd,
            )

    agents_text = "\n".join(read_lines("AGENTS.md", staged))
    for entry in REQUIRED_AGENTS_INDEX:
        if entry not in agents_text:
            add_violation(
                violations,
                "AGENTS.md",
                1,
                "root-index",
                f"根 AGENTS.md 索引缺少核心入口: {entry}",
                f"printf -- '- [{entry}](./{entry})\\n' >> AGENTS.md",
            )


def check_skill_contract(
    files: list[str],
    staged: bool,
    violations: list[tuple[str, int, str, str, str]],
) -> None:
    file_set = set(files)
    skill_dirs = sorted(
        {
            path.split("/")[2]
            for path in files
            if path.startswith(".agents/skills/") and len(path.split("/")) >= 3
        }
    )
    for name in skill_dirs:
        skill_md = f".agents/skills/{name}/SKILL.md"
        if skill_md not in file_set:
            add_violation(
                violations,
                skill_md,
                1,
                "skill-contract",
                f"技能目录 .agents/skills/{name}/ 缺少 SKILL.md",
                f"mkdir -p .agents/skills/{name} && printf -- '---\\nname: {name}\\ndescription: \\n---\\n' > {skill_md}",
            )

    prefix = ".agents/skills/verify-skill-manager/features/"
    for path in sorted(files):
        if not path.startswith(prefix) or not path.endswith(".md"):
            continue
        if Path(path).name == "README.md":
            continue
        lines = read_lines(path, staged)
        headings: list[tuple[int, str]] = []
        fence: str | None = None
        for lineno, line in enumerate(lines, start=1):
            stripped = line.lstrip()
            if stripped.startswith("```") or stripped.startswith("~~~"):
                marker = stripped[:3]
                if fence is None:
                    fence = marker
                elif fence == marker:
                    fence = None
                continue
            if fence is not None:
                continue
            if line.startswith("## "):
                headings.append((lineno, line[3:].strip()))
        actual = [title for _, title in headings]
        if actual != FEATURE_HEADINGS:
            mismatch = next(
                (
                    headings[i][0]
                    for i in range(min(len(actual), len(FEATURE_HEADINGS)))
                    if actual[i] != FEATURE_HEADINGS[i]
                ),
                headings[0][0] if headings else 1,
            )
            expected = " / ".join(FEATURE_HEADINGS)
            add_violation(
                violations,
                path,
                mismatch,
                "skill-contract",
                f"功能文件 H2 节必须严格按顺序为 {expected}，实际为 {' / '.join(actual) or '无'}",
                f"按顺序补齐并调整 {path} 的四个 H2 标题: {expected}",
            )


def check_generated_version(
    violations: list[tuple[str, int, str, str, str]],
) -> None:
    if os.environ.get("ALLOW_VERSION_EDIT") == "1":
        return
    if "src/version.blood" in staged_changed_files():
        add_violation(
            violations,
            "src/version.blood",
            1,
            "generated-version",
            "src/version.blood 由 scripts/gen-version.sh 生成，日常提交禁止修改",
            "git restore --staged src/version.blood  # 仅撤销暂存；确认丢弃工作区改动后再执行 git checkout -- src/version.blood",
        )


def check_no_fixed_sleep(
    paths: list[str], staged: bool, violations: list[tuple[str, int, str, str, str]]
) -> None:
    for path, lineno, line in iter_lines(paths, staged):
        if not path.startswith(".agents/skills/"):
            continue
        if "# sleep-ok:" in line:
            continue
        code = line.split("#", 1)[0]
        if not FIXED_SLEEP_RE.search(code):
            continue
        add_violation(
            violations,
            path,
            lineno,
            "no-fixed-sleep",
            "禁止固定 sleep 等待",
            '改用 control-skill-manager tui-wait --text <anchor>（"$H" tui-wait --text <anchor>）等待界面锚点；确需固定等待时在同一行标注 "# sleep-ok: <reason>"',
        )


def check_no_compat_markers(
    paths: list[str], staged: bool, violations: list[tuple[str, int, str, str, str]]
) -> None:
    for path, lineno, line in iter_lines(paths, staged):
        if path in NO_COMPAT_EXEMPT:
            continue
        matches = [m.group(0) for m in MARKER_RE.finditer(line)]
        for pattern in TOOLCHAIN_RES:
            matches.extend(m.group(0) for m in pattern.finditer(line))
        if not matches:
            continue
        joined = ", ".join(dict.fromkeys(matches))
        add_violation(
            violations,
            path,
            lineno,
            "no-compat-markers",
            f"禁止遗留标记或旧 Python 工具链引用: {joined}",
            f"删除 {path}:{lineno} 中的 {joined}，改用 Blood/just/verify-skill-manager 对应入口",
        )
    for path in paths:
        if path in NO_COMPAT_EXEMPT:
            continue
        path_hits = [m.group(0) for pattern in TOOLCHAIN_RES for m in pattern.finditer(path)]
        if Path(path).name == "pyproject.toml":
            path_hits.append("pyproject.toml")
        if path_hits:
            joined = ", ".join(dict.fromkeys(path_hits))
            add_violation(
                violations,
                path,
                1,
                "no-compat-markers",
                f"禁止旧 Python 工具链路径引用: {joined}",
                f"git rm {path}",
            )


def check_no_hardcoded_ansi(
    paths: list[str], staged: bool, violations: list[tuple[str, int, str, str, str]]
) -> None:
    scoped = [
        path
        for path in paths
        if path.endswith(".blood")
        and path != "src/style.blood"
        and not path.endswith("_tests.blood")
    ]
    for path, lineno, line in iter_lines(scoped, staged):
        if not HARDCODED_ANSI_RE.search(line):
            continue
        add_violation(
            violations,
            path,
            lineno,
            "no-hardcoded-ansi",
            "Blood 源码禁止裸写 ANSI 转义或硬编码 SGR 色码",
            "改用 `skill_manager.style` 的 `paint`、`display_width` 与 `STYLE_*`/符号常量（唯一真源为 src/style.blood）",
        )


def is_secret_name(path: str) -> bool:
    name = Path(path).name
    if name == ".env" or name.startswith(".env."):
        return True
    if name in SECRET_NAMES:
        return True
    return name.endswith(SECRET_SUFFIXES)


def check_secret_and_unicode(
    files: list[str],
    focus_paths: list[str],
    staged: bool,
    violations: list[tuple[str, int, str, str, str]],
) -> None:
    name_paths = staged_changed_files() if staged else files
    for path in name_paths:
        if not is_secret_name(path):
            continue
        add_violation(
            violations,
            path,
            1,
            "secret-and-unicode",
            "禁止提交 .env 或私钥文件",
            f"git rm --cached {path} && trash-put {path}",
        )
    for path, lineno, line in iter_lines(focus_paths, staged):
        if not UNICODE_CONTROL_RE.search(line):
            continue
        add_violation(
            violations,
            path,
            lineno,
            "secret-and-unicode",
            "禁止包含零宽或双向 Unicode 控制字符",
            "perl -CSD -i -pe 's/[\\x{061C}\\x{200B}-\\x{200F}\\x{202A}-\\x{202E}\\x{2060}-\\x{2064}\\x{2066}-\\x{2069}\\x{FEFF}]//g' "
            + path,
        )


def check_human_docs_isolation(
    staged: bool,
    base: str | None,
    violations: list[tuple[str, int, str, str, str]],
) -> None:
    reported: list[tuple[tuple[str, ...], tuple[str, ...]]] = []

    def inspect(scope: str, paths: list[str], fix: str) -> None:
        human, other = split_human_docs(paths)
        if not human or not other:
            return
        key = (tuple(human), tuple(other))
        if key in reported:
            return
        reported.append(key)
        add_violation(
            violations,
            human[0],
            1,
            "human-docs-isolation",
            f"{scope} 同时包含人读文档 {', '.join(human)} 与非人读文档 {', '.join(other)}；禁止在同一 PR 修改",
            fix,
        )

    if base is not None:
        range_paths = range_changed_paths(base)
        human, _ = split_human_docs(range_paths)
        files = " ".join(human) or "README.md"
        inspect(
            f"{base}...HEAD",
            range_paths,
            f"拆成两个独立 PR：git checkout {base} -- {files} && git commit --amend --no-edit",
        )
        return

    if staged:
        staged_paths = staged_paths_with_deletes()
        staged_human, _ = split_human_docs(staged_paths)
        staged_files = " ".join(staged_human) or "README.md"
        inspect(
            "暂存区",
            staged_paths,
            f"拆成两个独立 PR：git restore --staged {staged_files} 后先提交代码/agent 文档，人读文档另开 PR",
        )
        if current_feature_branch() is None:
            return
        branch_base = default_base_ref()
        if branch_base is None:
            return
        union = sorted(set(range_changed_paths(branch_base)) | set(staged_paths))
        human, _ = split_human_docs(union)
        files = " ".join(human) or "README.md"
        inspect(
            f"{branch_base}...HEAD 与暂存区并集",
            union,
            f"拆成两个独立 PR：未提交的人读文档执行 git restore --staged {files}；已提交的执行 git checkout {branch_base} -- {files} && git commit --amend --no-edit",
        )
        return

    if current_feature_branch() is None:
        return
    branch_base = default_base_ref()
    if branch_base is None:
        return
    range_paths = range_changed_paths(branch_base)
    human, _ = split_human_docs(range_paths)
    files = " ".join(human) or "README.md"
    inspect(
        f"{branch_base}...HEAD",
        range_paths,
        f"拆成两个独立 PR：git checkout {branch_base} -- {files} && git commit --amend --no-edit",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Repository mechanical guards")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--staged",
        action="store_true",
        help="Validate staged changes plus repository structural invariants",
    )
    mode.add_argument(
        "--base",
        metavar="REF",
        help="Reject PR changes under REF...HEAD that mix human docs with code/agent docs",
    )
    args = parser.parse_args()

    files = repo_files(args.staged)
    staged_files = staged_changed_files() if args.staged else []
    line_scope = staged_files if args.staged else files
    violations: list[tuple[str, int, str, str, str]] = []

    check_agents_size(files, args.staged, violations)
    check_no_claude_md(files, violations)
    check_docs_frontmatter(files, args.staged, violations)
    check_docs_links_and_root_index(files, args.staged, violations)
    check_skill_contract(files, args.staged, violations)
    if args.staged:
        check_generated_version(violations)
    check_no_fixed_sleep(line_scope, args.staged, violations)
    check_no_compat_markers(line_scope, args.staged, violations)
    check_no_hardcoded_ansi(line_scope, args.staged, violations)
    check_secret_and_unicode(files, line_scope, args.staged, violations)
    check_human_docs_isolation(args.staged, args.base, violations)

    if violations:
        for path, line, rule, message, fix in violations:
            location = f"{path}:{line}" if line else path
            print(f"{location}: [{rule}] {message}", file=sys.stderr)
            print(f"  fix: {fix}", file=sys.stderr)
        print(
            f"{len(violations)} violation(s) found by scripts/repo-lint.py",
            file=sys.stderr,
        )
        return 1
    mode = "staged" if args.staged else "full"
    print(f"repo-lint ({mode}): OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
