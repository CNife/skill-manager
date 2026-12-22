"""Mechanical guards for testable document contracts."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FEATURES_DIR = REPO_ROOT / ".agents" / "skills" / "verify-skill-manager" / "features"
FEATURE_SECTIONS = [
    "Sub-features",
    "How to get to it (user POV)",
    "Driving it with control-skill-manager",
    "Gotchas",
]
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
SKILLS_DIR = REPO_ROOT / ".agents" / "skills"
ROOT_INDEX_PATHS = [
    "GLOSSARY.md",
    "docs/agents/domain.md",
    "docs/agents/issue-tracker.md",
    "docs/agents/triage-labels.md",
    ".ael/",
    ".agents/skills/verify-skill-manager/SKILL.md",
    ".agents/skills/e2e-happy-path/SKILL.md",
]


def skill_package_errors(paths: list[Path]) -> list[str]:
    errors: list[str] = []
    for path in paths:
        if path.is_symlink() or not path.is_dir():
            continue
        if not (path / "SKILL.md").is_file():
            errors.append(f"missing SKILL.md in {path.name}")
    return errors


def root_index_errors(
    agents_text: str, required_paths: list[str], root: Path = REPO_ROOT
) -> list[str]:
    errors: list[str] = []
    for path in required_paths:
        if path not in agents_text:
            errors.append(f"missing root index entry {path}")
        if not (root / path).exists():
            errors.append(f"root index target missing from disk {path}")
    return errors


def feature_contract_errors(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    errors: list[str] = []
    if not lines or not lines[0].startswith("# "):
        errors.append("missing H1 on the first line")
    h1_lines = [index for index, line in enumerate(lines) if line.startswith("# ")]
    if len(h1_lines) != 1:
        errors.append(f"expected exactly one H1, found {len(h1_lines)}")
    first_h2 = next((index for index, line in enumerate(lines) if line.startswith("## ")), None)
    if first_h2 is None:
        errors.append("missing H2 sections")
        return errors
    intro = [line for line in lines[1:first_h2] if line.strip()]
    if not intro:
        errors.append("missing intro paragraph before first H2")
    h2_names = [line[3:] for line in lines if line.startswith("## ")]
    if h2_names != FEATURE_SECTIONS:
        errors.append(f"H2 sequence {h2_names!r} != {FEATURE_SECTIONS!r}")
    for index, line in enumerate(lines):
        if line.startswith("## ") and line[3:] in FEATURE_SECTIONS:
            next_heading = next(
                (i for i in range(index + 1, len(lines)) if lines[i].startswith("## ")),
                len(lines),
            )
            if not any(item.strip() for item in lines[index + 1 : next_heading]):
                errors.append(f"empty section {line[3:]!r}")
    return errors


def markdown_link_errors(path: Path) -> list[str]:
    errors: list[str] = []
    for match in LINK_RE.finditer(path.read_text(encoding="utf-8")):
        target = match.group(1).strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        target = target.split(" ", 1)[0]
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        local = target.split("#", 1)[0]
        if not local:
            continue
        resolved = (path.parent / local).resolve()
        if not resolved.exists():
            errors.append(f"{path.name}: broken link {target}")
    return errors


def _target_docs() -> list[Path]:
    docs = [REPO_ROOT / "AGENTS.md", REPO_ROOT / "GLOSSARY.md"]
    docs.extend(sorted((REPO_ROOT / "docs" / "agents").glob("*.md")))
    docs.extend(sorted((REPO_ROOT / ".agents" / "skills").glob("**/*.md")))
    return [path for path in docs if path.is_file()]


def test_feature_files_follow_the_four_section_contract() -> None:
    feature_files = sorted(FEATURES_DIR.glob("*.md"))
    feature_files = [path for path in feature_files if path.name != "README.md"]
    assert {path.name for path in feature_files} >= {
        "source-management.md",
        "sync-and-links.md",
        "enable-and-disable.md",
        "skill-board.md",
        "dual-scope-and-doctor.md",
    }
    errors = [
        f"{path.name}: {error}" for path in feature_files for error in feature_contract_errors(path)
    ]
    assert errors == []


def test_feature_index_links_every_feature_file() -> None:
    readme = FEATURES_DIR / "README.md"
    text = readme.read_text(encoding="utf-8")
    feature_files = sorted(
        path.name for path in FEATURES_DIR.glob("*.md") if path.name != "README.md"
    )
    missing = [name for name in feature_files if f"(./{name})" not in text]
    assert missing == []
    assert markdown_link_errors(readme) == []


def test_feature_contract_check_rejects_bad_structure(tmp_path: Path) -> None:
    bad = tmp_path / "bad.md"
    bad.write_text("# Title\n\nIntro.\n\n## Gotchas\n\nLater.\n", encoding="utf-8")
    errors = feature_contract_errors(bad)
    assert any("H2 sequence" in error for error in errors)
    empty = tmp_path / "empty.md"
    empty.write_text("# Title\n\n## Sub-features\n\nx\n", encoding="utf-8")
    assert feature_contract_errors(empty)
    no_intro = tmp_path / "no-intro.md"
    no_intro.write_text(
        "# Title\n\n## Sub-features\n\nx\n\n## How to get to it (user POV)\n\nx\n\n"
        "## Driving it with control-skill-manager\n\nx\n\n## Gotchas\n\nx\n",
        encoding="utf-8",
    )
    assert any("intro" in error for error in feature_contract_errors(no_intro))


def test_target_doc_relative_links_resolve() -> None:
    errors = [error for path in _target_docs() for error in markdown_link_errors(path)]
    assert errors == []


def test_markdown_link_check_catches_broken_links(tmp_path: Path) -> None:
    broken = tmp_path / "broken.md"
    broken.write_text("See [missing](./does-not-exist.md).\n", encoding="utf-8")
    assert markdown_link_errors(broken) == ["broken.md: broken link ./does-not-exist.md"]


def test_repo_skill_directories_have_skill_md() -> None:
    assert skill_package_errors(sorted(SKILLS_DIR.iterdir())) == []


def test_skill_package_check_catches_orphan_directory(tmp_path: Path) -> None:
    orphan = tmp_path / "orphan-scripts"
    orphan.mkdir()
    (orphan / "run.sh").write_text("echo hi\n", encoding="utf-8")
    assert skill_package_errors([orphan]) == ["missing SKILL.md in orphan-scripts"]


def test_root_agents_index_covers_on_demand_assets() -> None:
    text = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert root_index_errors(text, ROOT_INDEX_PATHS) == []


def test_root_index_check_catches_missing_entry(tmp_path: Path) -> None:
    assert root_index_errors("See GLOSSARY.md only.\n", ROOT_INDEX_PATHS) == [
        "missing root index entry docs/agents/domain.md",
        "missing root index entry docs/agents/issue-tracker.md",
        "missing root index entry docs/agents/triage-labels.md",
        "missing root index entry .ael/",
        "missing root index entry .agents/skills/verify-skill-manager/SKILL.md",
        "missing root index entry .agents/skills/e2e-happy-path/SKILL.md",
    ]
    assert root_index_errors("missing.md\n", ["missing.md"], tmp_path) == [
        "root index target missing from disk missing.md"
    ]
