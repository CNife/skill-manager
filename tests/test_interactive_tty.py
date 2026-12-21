# ruff: noqa: RUF001
"""Real-terminal checks for the interactive picker and board anchors."""

from __future__ import annotations

import fcntl
import json
import os
import pty
import re
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time
from pathlib import Path

from helpers import skill_md

ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07")


class PtySession:
    def __init__(self, args: list[str], *, cwd: Path, cols: int = 120, rows: int = 36) -> None:
        self.master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        env = os.environ.copy()
        env.pop("NO_COLOR", None)
        env["TERM"] = "xterm-256color"
        self.err_file = tempfile.TemporaryFile()  # noqa: SIM115
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "skill_manager", *args],
            stdin=slave,
            stdout=slave,
            stderr=self.err_file,
            cwd=str(cwd),
            env=env,
            close_fds=True,
        )
        os.close(slave)
        self.raw = b""

    def _pump(self, timeout: float) -> bool:
        ready, _, _ = select.select([self.master], [], [], timeout)
        if not ready:
            return False
        try:
            chunk = os.read(self.master, 65536)
        except OSError:
            return False
        if not chunk:
            return False
        self.raw += chunk
        return True

    def clean_text(self) -> str:
        return ANSI.sub("", self.raw.decode("utf-8", errors="replace"))

    def read_until(self, text: str, *, timeout: float = 10.0) -> str:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if text in self.clean_text():
                return self.clean_text()
            self._pump(min(0.2, max(0.0, deadline - time.monotonic())))
        raise AssertionError(f"timed out waiting for {text!r}; output={self.clean_text()!r}")

    def send(self, data: bytes) -> None:
        os.write(self.master, data)

    def wait_exit(self, *, timeout: float = 10.0) -> tuple[int, str, str]:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self._pump(0.1)
            if self.proc.poll() is not None:
                break
        if self.proc.poll() is None:
            self.proc.kill()
            raise AssertionError(f"process did not exit; output={self.clean_text()!r}")
        while self._pump(0.02):
            pass
        self.err_file.seek(0)
        stderr = self.err_file.read().decode("utf-8", errors="replace")
        code = self.proc.wait(timeout=5)
        os.close(self.master)
        self.err_file.close()
        return code, self.clean_text(), stderr


def _seed_cache(tmp_path: Path, make_source_repo, skills: dict[str, str]):
    from skill_manager import paths
    from skill_manager.config import GlobalConfig, save_global_config
    from skill_manager.sources import clone_source

    upstream = make_source_repo("waza", skills)
    cfg = GlobalConfig()
    clone_source("tw93/Waza", cfg, paths.repos_cache_dir(), url=f"file://{upstream}")
    save_global_config(paths.config_file(), cfg)
    project = tmp_path / "proj"
    project.mkdir()
    return project


def test_board_prompt_filter_counter_and_cancel(tmp_path: Path, make_source_repo) -> None:
    project = _seed_cache(
        tmp_path, make_source_repo, {"skills/read": skill_md("read", "Read things")}
    )
    (project / ".skill-manager.json").write_text('{"skills": []}\n', encoding="utf-8")
    session = PtySession([], cwd=project)
    session.read_until("Skills (project scope)")
    session.send(b"read")
    session.read_until("/ read...")
    session.send(b" ")
    session.read_until("unsaved +1 −0")
    session.raw = b""
    session.send(b"\x1b")
    session.read_until("unsaved +1 −0")
    session.send(b"\x1b")
    code, _output, stderr = session.wait_exit()
    assert code == 1
    assert "Cancelled." in stderr


def test_enable_and_disable_prompt_anchors_cancel_cleanly(tmp_path: Path, make_source_repo) -> None:
    project = _seed_cache(
        tmp_path,
        make_source_repo,
        {"skills/read": skill_md("read", "Read things"), "skills/write": skill_md("write")},
    )
    (project / ".skill-manager.json").write_text('{"skills": []}\n', encoding="utf-8")

    enable = PtySession(["enable"], cwd=project)
    enable.read_until("Select source")
    enable.send(b"\r")
    enable.read_until("Enable skills")
    enable.send(b"\x03")
    code, _output, stderr = enable.wait_exit()
    assert code == 1
    assert "Cancelled." in stderr

    (project / ".skill-manager.json").write_text(
        json.dumps({"skills": [{"name": "read", "repo": "tw93/Waza", "path": "skills/read"}]}),
        encoding="utf-8",
    )
    disable = PtySession(["disable"], cwd=project)
    disable.read_until("Disable skills")
    disable.send(b"\x03")
    code, _output, stderr = disable.wait_exit()
    assert code == 1
    assert "Cancelled." in stderr
