"""Symlink management for project and global skills.

ensure_link creates or updates a symlink in ``.agents/skills/`` pointing into
the source cache, and prune_managed_links removes undeclared symlinks whose
targets lie inside the source cache. External symlinks and real directories or
files are never modified.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from skill_manager.config import SkillRef


class LinkError(Exception):
    """Raised when a skill's source path is missing or has no SKILL.md."""


@dataclass(frozen=True)
class LinkResult:
    name: str
    action: str
    target: Path


def _resolve_link_target(link: Path) -> Path:
    stored = Path(os.readlink(link))
    if stored.is_absolute():
        return stored.resolve()
    return (link.parent / stored).resolve()


def link_points_to(link: Path, target: Path) -> bool:
    """True if ``link`` is a symlink whose stored target resolves to ``target``."""
    if not link.is_symlink():
        return False
    return _resolve_link_target(link) == target.resolve()


def is_managed_link(link: Path, cache_root: Path) -> bool:
    """True if ``link`` is a symlink whose target resolves inside ``cache_root``."""
    if not link.is_symlink():
        return False
    resolved = _resolve_link_target(link)
    cache_resolved = cache_root.resolve()
    return resolved != cache_resolved and resolved.is_relative_to(cache_resolved)


def ensure_link(skill: SkillRef, cache_root: Path, skills_dir: Path) -> LinkResult:
    """Create, verify, or retarget a managed symlink for ``skill`` under ``skills_dir``."""
    if "/" in skill.name or skill.name in (".", ".."):
        raise LinkError(f"skill name {skill.name!r} is not a safe single link component")
    repo_root = (cache_root / skill.repo).resolve()
    target = (repo_root / skill.path).resolve()
    if not target.is_relative_to(repo_root):
        raise LinkError(f"skill {skill.name!r} path {skill.path!r} escapes repo {skill.repo}")
    if not target.is_dir():
        raise LinkError(f"skill {skill.name!r} path {skill.path!r} not found in {skill.repo}")
    if not (target / "SKILL.md").is_file():
        raise LinkError(f"skill {skill.name!r}: no SKILL.md at {target}")

    link = skills_dir / skill.name
    if link.is_symlink():
        if link_points_to(link, target):
            return LinkResult(skill.name, "exists", target)
        if is_managed_link(link, cache_root):
            link.unlink()
            os.symlink(target, link)
            return LinkResult(skill.name, "updated", target)
        return LinkResult(skill.name, "skipped", target)
    if link.exists():
        return LinkResult(skill.name, "skipped", target)

    skills_dir.mkdir(parents=True, exist_ok=True)
    os.symlink(target, link)
    return LinkResult(skill.name, "created", target)


def find_stale_managed_links(
    declared_names: set[str],
    cache_root: Path,
    skills_dir: Path,
) -> list[Path]:
    """Return sorted undeclared symlinks in ``skills_dir`` pointing inside ``cache_root``."""
    if not skills_dir.is_dir():
        return []
    stale: list[Path] = []
    for entry in sorted(skills_dir.iterdir(), key=lambda p: p.name):
        if entry.name in declared_names:
            continue
        if is_managed_link(entry, cache_root):
            stale.append(entry)
    return stale


def prune_managed_links(
    declared_names: set[str],
    cache_root: Path,
    skills_dir: Path,
) -> list[LinkResult]:
    """Remove undeclared managed symlinks in ``skills_dir`` and return removal results."""
    removed: list[LinkResult] = []
    for entry in find_stale_managed_links(declared_names, cache_root, skills_dir):
        entry.unlink()
        removed.append(LinkResult(entry.name, "removed", entry))
    return removed
