"""Issue #46: enable/sync network-behavior split + real update feedback.

Invariant under test: only ``sync`` and ``source update`` may update already
cached content. ``enable`` only declares + clones when missing + links.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from helpers import skill_md
from typer.testing import CliRunner

from skill_manager import paths
from skill_manager.cli import app, run_enable, run_sync
from skill_manager.config import GlobalConfig, load_skill_declarations, save_global_config
from skill_manager.render import Outcome
from skill_manager.sources import clone_source

runner = CliRunner()


def _write_config(project: Path, skills: list[dict]) -> None:
    (project / ".skill-manager.json").write_text(json.dumps({"skills": skills}), encoding="utf-8")


def _parse_json(result) -> dict:
    assert result.stdout.strip(), f"empty stdout; stderr={result.stderr!r} output={result.output!r}"
    assert result.stderr == ""
    return json.loads(result.stdout)


class _RecordingProgress:
    def __init__(self) -> None:
        self.events: list[tuple[str, object]] = []

    def begin(self, labels: list[str], actions: list[str]) -> None:
        self.events.append(("begin", (list(labels), list(actions))))

    def start(self, text: str) -> None:
        self.events.append(("start", text))

    def done(self, text: str) -> None:
        self.events.append(("done", text))

    def emit(self, outcome: object) -> None:
        self.events.append(("emit", outcome))


def _seed_cached(
    tmp_path: Path,
    make_source_repo,
    skills: dict[str, str] | None = None,
    *,
    repo: str = "tw93/Waza",
    source_name: str = "waza",
) -> tuple[Path, Path, str]:
    """Clone a file:// source into the isolated XDG cache; return (upstream, cache_repo, head)."""
    skills = skills or {"skills/read": skill_md("read")}
    upstream = make_source_repo(source_name, skills)
    cfg = GlobalConfig()
    head = clone_source(repo, cfg, paths.repos_cache_dir(), url=f"file://{upstream}")
    save_global_config(paths.config_file(), cfg)
    return upstream, paths.repos_cache_dir() / repo, head


def _break_remote(cache_repo: Path) -> None:
    """Point origin at a nonexistent path so any pull fails (offline stand-in)."""
    subprocess.run(
        ["git", "remote", "set-url", "origin", "file:///nonexistent/offline"],
        cwd=cache_repo,
        check=True,
        capture_output=True,
    )


def _advance_upstream(upstream: Path, git, marker: str = "advance") -> str:
    (upstream / "note.txt").write_text(marker, encoding="utf-8")
    git(["add", "."], upstream)
    git(["commit", "-m", marker], upstream)
    out = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=upstream, check=True, capture_output=True, text=True
    )
    return out.stdout.strip()


def _cached_head(owner_repo: str) -> str:
    out = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=paths.repos_cache_dir() / owner_repo,
        check=True,
        capture_output=True,
        text=True,
    )
    return out.stdout.strip()


# ── offline behavior: enable works from cache, sync must reach the remote ────


def test_enable_offline_with_cache_succeeds(
    tmp_path: Path, make_source_repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cached source + unreachable remote: enable still succeeds (no pull)."""
    _upstream, cache_repo, _head = _seed_cached(tmp_path, make_source_repo)
    _break_remote(cache_repo)
    project = tmp_path / "proj"
    project.mkdir()
    _write_config(project, [])
    monkeypatch.chdir(project)

    result = runner.invoke(app, ["enable", "tw93/Waza", "read"])
    assert result.exit_code == 0, result.output
    proj = load_skill_declarations(project / ".skill-manager.json")
    assert [s.name for s in proj.skills] == ["read"]
    assert (project / ".agents" / "skills" / "read").is_symlink()


def test_sync_offline_raises(
    tmp_path: Path, make_source_repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cached source + unreachable remote: sync fails loudly (sync's job is pulling)."""
    _upstream, cache_repo, _head = _seed_cached(tmp_path, make_source_repo)
    _break_remote(cache_repo)
    project = tmp_path / "proj"
    project.mkdir()
    _write_config(project, [{"name": "read", "repo": "tw93/Waza", "path": "skills/read"}])
    monkeypatch.chdir(project)

    result = runner.invoke(app, ["sync"])
    assert result.exit_code == 1
    body = _parse_json(result)
    assert body["ok"] is False
    assert body["error"]["code"] == "source_error"
    assert "failed" in body["error"]["message"]


# ── enable clones missing sources, never pulls ───────────────────────────────


def test_enable_uncached_clones_and_registers(
    tmp_path: Path, make_source_repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """enable on an uncached repo clones it and registers it in the global config."""
    upstream = make_source_repo("waza", {"skills/read": skill_md("read")})
    project = tmp_path / "proj"
    project.mkdir()
    _write_config(project, [])
    monkeypatch.chdir(project)

    result = run_enable(
        project / ".skill-manager.json",
        paths.config_file(),
        paths.repos_cache_dir(),
        project / ".agents" / "skills",
        repo="tw93/Waza",
        names=["read"],
        url_resolver=lambda _r: f"file://{upstream}",
    )
    assert result.outcomes[0].action == "enabled"
    assert (paths.repos_cache_dir() / "tw93" / "Waza" / ".git").is_dir()
    gcfg = json.loads(paths.config_file().read_text())
    assert "tw93/Waza" in gcfg["sources"]
    assert (project / ".agents" / "skills" / "read").is_symlink()
    assert result.sync is not None
    assert result.sync.sources[0].action == "cloned"


def test_enable_uncached_repo_visible_in_source_list(
    tmp_path: Path, make_source_repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """After auto-cloning, ``source list`` shows the registered repo."""
    upstream = make_source_repo("waza", {"skills/read": skill_md("read")})
    project = tmp_path / "proj"
    project.mkdir()
    _write_config(project, [])
    monkeypatch.chdir(project)
    monkeypatch.setattr("skill_manager.sources.repo_url", lambda r: f"file://{upstream}")

    result = runner.invoke(app, ["enable", "tw93/Waza", "read"])
    assert result.exit_code == 0, result.output
    listed = runner.invoke(app, ["source", "list"])
    assert listed.exit_code == 0, listed.output
    listed_body = _parse_json(listed)
    assert [source["repo"] for source in listed_body["data"]["sources"]] == ["tw93/Waza"]


def test_enable_does_not_pull_cached_repo(
    tmp_path: Path, make_source_repo, monkeypatch: pytest.MonkeyPatch, git
) -> None:
    """enable leaves a cached repo's HEAD untouched even when upstream moved."""
    upstream, _cache_repo, head = _seed_cached(tmp_path, make_source_repo)
    _advance_upstream(upstream, git)
    project = tmp_path / "proj"
    project.mkdir()
    _write_config(project, [])
    monkeypatch.chdir(project)

    progress = _RecordingProgress()
    result = run_enable(
        project / ".skill-manager.json",
        paths.config_file(),
        paths.repos_cache_dir(),
        project / ".agents" / "skills",
        repo="tw93/Waza",
        names=["read"],
        progress=progress,
    )
    assert result.outcomes[0].action == "enabled"
    assert _cached_head("tw93/Waza") == head
    assert not any("pulling" in text or "pulled" in text for _kind, text in progress.events)


def test_enable_does_not_update_other_declared_source(
    tmp_path: Path, make_source_repo, monkeypatch: pytest.MonkeyPatch, git
) -> None:
    """enable only touches the target repo; other declared sources keep their HEAD."""
    upstream_a = make_source_repo("alpha", {"skills/a": skill_md("a")})
    upstream_b = make_source_repo("beta", {"skills/b": skill_md("b")})
    cfg = GlobalConfig()
    head_a = clone_source("al/Alpha", cfg, paths.repos_cache_dir(), url=f"file://{upstream_a}")
    head_b = clone_source("be/Beta", cfg, paths.repos_cache_dir(), url=f"file://{upstream_b}")
    save_global_config(paths.config_file(), cfg)
    project = tmp_path / "proj"
    project.mkdir()
    _write_config(project, [{"name": "a", "repo": "al/Alpha", "path": "skills/a"}])
    _advance_upstream(upstream_a, git)  # a pull would move Alpha's cached HEAD
    monkeypatch.chdir(project)

    result = run_enable(
        project / ".skill-manager.json",
        paths.config_file(),
        paths.repos_cache_dir(),
        project / ".agents" / "skills",
        repo="be/Beta",
        names=["b"],
    )
    assert result.outcomes[0].action == "enabled"
    assert _cached_head("al/Alpha") == head_a
    assert _cached_head("be/Beta") == head_b


# ── source update: honest up-to-date vs old→new feedback ─────────────────────


def test_source_update_noop_reports_up_to_date(
    tmp_path: Path, make_source_repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An empty pull reports the up_to_date action and current commit."""
    _upstream, _cache_repo, head = _seed_cached(tmp_path, make_source_repo)
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.chdir(project)

    result = runner.invoke(app, ["source", "update"])
    assert result.exit_code == 0, result.output
    body = _parse_json(result)
    assert body["data"]["updates"] == [
        {"action": "up_to_date", "repo": "tw93/Waza", "commit": head}
    ]


def test_source_update_pulled_reports_old_new(
    tmp_path: Path, make_source_repo, monkeypatch: pytest.MonkeyPatch, git
) -> None:
    """A real pull reports old and new commit fields in the JSON result."""
    upstream, _cache_repo, old = _seed_cached(tmp_path, make_source_repo)
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.chdir(project)

    new = _advance_upstream(upstream, git)
    body = _parse_json(runner.invoke(app, ["source", "update"]))
    assert body["data"]["updates"] == [
        {
            "action": "updated",
            "repo": "tw93/Waza",
            "commit": new,
            "old_commit": old,
            "new_commit": new,
        }
    ]

    new2 = _advance_upstream(upstream, git, marker="advance2")
    second_update = runner.invoke(app, ["source", "update"])
    assert second_update.exit_code == 0, second_update.output
    assert _parse_json(second_update)["data"]["updates"] == [
        {
            "action": "updated",
            "repo": "tw93/Waza",
            "commit": new2,
            "old_commit": new,
            "new_commit": new2,
        }
    ]


# ── sync: progress events + JSON result actions ──────────────────────────────


def test_run_sync_progress_sink_reports_actions(
    tmp_path: Path, make_source_repo, monkeypatch: pytest.MonkeyPatch, git
) -> None:
    """run_sync streams one permanent outcome per operation, links included."""
    upstream, _cache_repo, head = _seed_cached(tmp_path, make_source_repo)
    project = tmp_path / "proj"
    project.mkdir()
    _write_config(project, [{"name": "read", "repo": "tw93/Waza", "path": "skills/read"}])
    monkeypatch.chdir(project)

    first_progress = _RecordingProgress()
    first = run_sync(
        project / ".skill-manager.json",
        paths.config_file(),
        paths.repos_cache_dir(),
        project / ".agents" / "skills",
        progress=first_progress,
    )
    assert [kind for kind, _payload in first_progress.events] == [
        "begin",
        "start",
        "emit",
        "emit",
    ]
    assert first_progress.events[0][1][0] == ["tw93/Waza", "read"]
    assert first_progress.events[1] == ("start", "pulling tw93/Waza...")
    assert first_progress.events[2] == ("emit", Outcome("tw93/Waza", "up-to-date", head[:8]))
    link = first_progress.events[3][1]
    assert (link.label, link.action) == ("read", "linked")
    assert link.detail.endswith("tw93/Waza/skills/read")
    assert [source.action for source in first.sources] == ["up_to_date"]
    assert [link.action for link in first.links] == ["created"]

    new = _advance_upstream(upstream, git)
    updated_progress = _RecordingProgress()
    updated = run_sync(
        project / ".skill-manager.json",
        paths.config_file(),
        paths.repos_cache_dir(),
        project / ".agents" / "skills",
        progress=updated_progress,
    )
    assert [kind for kind, _payload in updated_progress.events] == [
        "begin",
        "start",
        "emit",
        "emit",
    ]
    assert updated_progress.events[1] == ("start", "pulling tw93/Waza...")
    assert updated_progress.events[2] == (
        "emit",
        Outcome("tw93/Waza", "updated", f"{head[:8]} → {new[:8]}"),
    )
    link = updated_progress.events[3][1]
    assert (link.label, link.action) == ("read", "already linked")
    assert [source.action for source in updated.sources] == ["updated"]
    assert [link.action for link in updated.links] == ["exists"]


def test_sync_json_reports_action_and_commits(
    tmp_path: Path, make_source_repo, monkeypatch: pytest.MonkeyPatch, git
) -> None:
    """sync JSON sources entries distinguish up_to_date vs updated with old/new commits."""
    upstream, _cache_repo, head = _seed_cached(tmp_path, make_source_repo)
    project = tmp_path / "proj"
    project.mkdir()
    _write_config(project, [{"name": "read", "repo": "tw93/Waza", "path": "skills/read"}])
    monkeypatch.chdir(project)

    body = _parse_json(runner.invoke(app, ["sync"]))
    assert body["data"]["sources"] == [
        {"repo": "tw93/Waza", "commit": head, "action": "up_to_date"}
    ]

    new = _advance_upstream(upstream, git)
    body = _parse_json(runner.invoke(app, ["sync"]))
    assert body["data"]["sources"] == [
        {
            "repo": "tw93/Waza",
            "commit": new,
            "action": "updated",
            "old_commit": head,
            "new_commit": new,
        }
    ]
