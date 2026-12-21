"""Contract tests for the isolated verification harness script."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
HELPER = (
    REPO_ROOT / ".agents" / "skills" / "verify-skill-manager" / "scripts" / "control-skill-manager"
)


def _run(
    args: list[str],
    *,
    tmp: Path,
    run_id: str,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    tmp.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["TMPDIR"] = str(tmp)
    env["VERIFY_SM_RUN_ID"] = run_id
    env.pop("GIT_CONFIG_GLOBAL", None)
    env.update(extra_env or {})
    return subprocess.run(
        [sys.executable, str(HELPER), *args],
        cwd=REPO_ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


def _json(stdout: str) -> dict:
    return json.loads(stdout)


def test_init_cli_inspect_and_cleanup_contract(tmp_path: Path) -> None:
    tmp = tmp_path / "tmp"
    evidence = tmp_path / "evidence"
    run_id = "run.special_01"
    init = _run(
        ["init", "--mode", "offline", "--no-sync", "--evidence-dir", str(evidence)],
        tmp=tmp,
        run_id=run_id,
    )
    assert init.returncode == 0, init.stderr
    meta = _json(init.stdout)
    assert set(meta) >= {
        "run_id",
        "binary",
        "version",
        "mode",
        "sandbox_dir",
        "evidence_dir",
        "home_dir",
        "config_dir",
        "cache_dir",
        "project_dir",
        "tmux_socket",
        "seed_commits",
    }
    sandbox = Path(meta["sandbox_dir"])
    assert sandbox.is_relative_to(tmp.resolve())
    assert not Path(meta["evidence_dir"]).is_relative_to(sandbox)

    add = _run(
        ["cli", "--evidence", "cli/add.json", "--", "source", "add", "acme/alpha"],
        tmp=tmp,
        run_id=run_id,
    )
    assert add.returncode == 0, add.stderr
    add_body = _json(add.stdout)
    assert add_body["ok"] is True
    assert add_body["data"]["action"] == "added"
    assert len(add_body["data"]["commit"]) == 40

    enable = _run(
        ["cli", "--evidence", "cli/enable.json", "--", "enable", "acme/alpha", "read"],
        tmp=tmp,
        run_id=run_id,
    )
    assert enable.returncode == 0, enable.stderr

    inspect = _run(["inspect", "--evidence", "state.json"], tmp=tmp, run_id=run_id)
    assert inspect.returncode == 0, inspect.stderr
    snapshot = _json(inspect.stdout)
    assert set(snapshot) == {
        "timestamp",
        "run_id",
        "project_config",
        "project_links",
        "global_skills_config",
        "global_links",
        "global_config",
        "cached_repos",
    }
    assert snapshot["project_config"]["skills"] == [
        {"name": "read", "repo": "acme/alpha", "path": "skills/read"}
    ]
    links = {item["name"]: item for item in snapshot["project_links"]}
    assert links["read"]["is_symlink"] is True
    assert links["read"]["skill_md_first_line"] == "---"
    cached = snapshot["cached_repos"]["acme/alpha"]
    assert cached["has_git"] is True
    assert "skills/read/SKILL.md" in cached["worktree_files"]
    assert "docs/notes.txt" not in cached["worktree_files"]

    cleanup = _run(["cleanup"], tmp=tmp, run_id=run_id)
    assert cleanup.returncode == 0, cleanup.stderr
    assert not sandbox.exists()
    assert (evidence / "cli" / "add.json").is_file()
    assert (evidence / "state.json").is_file()


def test_harness_rejects_escapes_and_ignores_host_git_config(tmp_path: Path) -> None:
    tmp = tmp_path / "tmp"
    run_id = "isolation"
    init = _run(["init", "--mode", "offline", "--no-sync"], tmp=tmp, run_id=run_id)
    assert init.returncode == 0, init.stderr
    meta = _json(init.stdout)
    sandbox = Path(meta["sandbox_dir"]).resolve()

    poison = tmp_path / "bad.gitconfig"
    poison.write_text("[broken\n", encoding="utf-8")
    add = _run(
        ["cli", "--", "source", "add", "acme/alpha"],
        tmp=tmp,
        run_id=run_id,
        extra_env={"GIT_CONFIG_GLOBAL": str(poison)},
    )
    assert add.returncode == 0, add.stderr

    escape = _run(
        ["cli", "--evidence", "../escape.json", "--", "list"],
        tmp=tmp,
        run_id=run_id,
    )
    assert escape.returncode != 0
    assert "escapes evidence_dir" in escape.stderr
    assert not (Path(meta["evidence_dir"]).parent / "escape.json").exists()

    outside = tmp_path / "outside"
    outside.mkdir()
    bad_cwd = _run(
        ["cli", "--cwd", str(outside), "--", "list"],
        tmp=tmp,
        run_id=run_id,
    )
    assert bad_cwd.returncode != 0
    assert "escapes sandbox_dir" in bad_cwd.stderr

    good_cwd = _run(
        ["cli", "--cwd", str(sandbox / "project"), "--", "list"],
        tmp=tmp,
        run_id=run_id,
    )
    assert good_cwd.returncode == 0, good_cwd.stderr

    bad_id = _run(["init", "--no-sync"], tmp=tmp, run_id="../escape")
    assert bad_id.returncode != 0
    assert "Invalid run_id" in bad_id.stderr

    cleanup = _run(["cleanup"], tmp=tmp, run_id=run_id)
    assert cleanup.returncode == 0, cleanup.stderr


def test_reset_reseed_rejected_in_github_mode(tmp_path: Path) -> None:
    tmp = tmp_path / "tmp"
    run_id = "github-reset"
    init = _run(["init", "--mode", "github", "--no-sync"], tmp=tmp, run_id=run_id)
    assert init.returncode == 0, init.stderr
    meta = _json(init.stdout)

    rejected = _run(["reset", "--reseed"], tmp=tmp, run_id=run_id)
    assert rejected.returncode != 0
    assert "--reseed is only available in offline mode" in rejected.stderr

    reset = _run(["reset"], tmp=tmp, run_id=run_id)
    assert reset.returncode == 0, reset.stderr
    assert _json(reset.stdout)["reset"] is True

    cleanup = _run(["cleanup"], tmp=tmp, run_id=run_id)
    assert cleanup.returncode == 0, cleanup.stderr
    assert not Path(meta["sandbox_dir"]).exists()
