"""Cross-scope overlap identity uses ``(repo, path)`` everywhere, not repo alone."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from helpers import skill_md

from skill_manager import paths
from skill_manager.cli import NotFoundError, run_board, run_enable, run_list
from skill_manager.config import (
    SkillDeclarations,
    SkillRef,
    load_global_config,
    load_skill_declarations,
    save_global_config,
    save_skill_declarations,
)
from skill_manager.sources import clone_source


class _KeysBoard:
    def __init__(self, keys: list[str]) -> None:
        self.keys = keys

    def select(self, board):
        return list(self.keys)


def _env(tmp_path: Path, make_source_repo, skills: dict[str, str] | None = None):
    skills = skills or {
        "skills/read": skill_md("read"),
        "plugins/waza/skills/read": skill_md("read"),
    }
    upstream = make_source_repo("waza", skills)
    project = tmp_path / "proj"
    project.mkdir()
    cache = tmp_path / "repos"
    gconfig = tmp_path / "config.json"
    cfg = load_global_config(gconfig)
    clone_source("tw93/Waza", cfg, cache, url=f"file://{upstream}")
    save_global_config(gconfig, cfg)
    return project, cache, gconfig, project / ".agents" / "skills"


def _write_global(path: Path, path_value: str) -> None:
    paths.global_skills_config_path().write_text(
        json.dumps({"skills": [{"name": "read", "repo": "tw93/Waza", "path": path_value}]}),
        encoding="utf-8",
    )


def _config(*skills: SkillRef) -> SkillDeclarations:
    return SkillDeclarations(skills=list(skills))


def test_enable_cross_scope_same_repo_different_path_errors(
    tmp_path: Path, make_source_repo
) -> None:
    project, cache, gconfig, skills_dir = _env(tmp_path, make_source_repo)
    save_skill_declarations(project / ".skill-manager.json", _config())
    _write_global(paths.global_skills_config_path(), "plugins/waza/skills/read")
    with pytest.raises(NotFoundError) as exc:
        run_enable(
            project / ".skill-manager.json",
            gconfig,
            cache,
            skills_dir,
            repo="tw93/Waza",
            names=["skills/read"],
        )
    assert "already enabled globally" in str(exc.value)
    assert "plugins/waza/skills/read" in str(exc.value)
    assert load_skill_declarations(project / ".skill-manager.json").skills == []


def test_list_same_repo_different_path_is_conflict(tmp_path: Path, make_source_repo) -> None:
    project, cache, gconfig, skills_dir = _env(tmp_path, make_source_repo)
    save_skill_declarations(
        project / ".skill-manager.json",
        _config(SkillRef("read", "tw93/Waza", "skills/read")),
    )
    _write_global(paths.global_skills_config_path(), "plugins/waza/skills/read")
    result = run_list(project / ".skill-manager.json", gconfig, cache, skills_dir)
    assert result.skills[0].enabled_globally is True
    assert result.skills[0].global_conflict is True
    assert [warning["code"] for warning in result.warnings] == ["global_conflict"]


def test_list_same_repo_same_path_is_benign(tmp_path: Path, make_source_repo) -> None:
    project, cache, gconfig, skills_dir = _env(tmp_path, make_source_repo)
    save_skill_declarations(
        project / ".skill-manager.json",
        _config(SkillRef("read", "tw93/Waza", "skills/read")),
    )
    _write_global(paths.global_skills_config_path(), "skills/read")
    result = run_list(project / ".skill-manager.json", gconfig, cache, skills_dir)
    assert result.skills[0].enabled_globally is True
    assert result.skills[0].global_conflict is False
    assert result.warnings == []


def test_board_same_repo_different_path_rejected_atomically(
    tmp_path: Path, make_source_repo
) -> None:
    project, cache, gconfig, skills_dir = _env(tmp_path, make_source_repo)
    config = project / ".skill-manager.json"
    save_skill_declarations(config, _config())
    _write_global(paths.global_skills_config_path(), "plugins/waza/skills/read")
    with pytest.raises(NotFoundError) as exc:
        run_board(
            config,
            gconfig,
            cache,
            skills_dir,
            ui=_KeysBoard(["tw93/Waza:skills/read"]),
        )
    assert "cross-scope name conflict" in str(exc.value)
    assert "skill-manager --global disable read" in str(exc.value)
    assert load_skill_declarations(config).skills == []
