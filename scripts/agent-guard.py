#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIT_OPTIONS_WITH_VALUE = {
    "-C",
    "-c",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--super-prefix",
    "--config-env",
    "--exec-path",
}
WRAPPERS = {"sudo", "env", "command", "nohup", "time"}


def split_segments(command: str) -> list[str]:
    return [part for part in re.split(r"(?:&&|\|\||[;|\n])", command) if part.strip()]


def tokenize(segment: str) -> list[str]:
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


def strip_wrappers(tokens: list[str]) -> list[str]:
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", token):
            index += 1
            continue
        if token in WRAPPERS:
            index += 1
            continue
        if index > 0 and tokens[index - 1] in WRAPPERS and token.startswith("-"):
            index += 1
            continue
        break
    return tokens[index:]


def git_invocations(command: str):
    for segment in split_segments(command):
        tokens = tokenize(segment)
        for index, token in enumerate(tokens):
            if token != "git" and not token.endswith("/git"):
                continue
            rest = tokens[index + 1 :]
            pos = 0
            while pos < len(rest) and rest[pos].startswith("-"):
                option = rest[pos]
                pos += 1
                if option in GIT_OPTIONS_WITH_VALUE and pos < len(rest):
                    pos += 1
            if pos < len(rest) and rest[pos] in {"commit", "push"}:
                yield rest[pos], rest[pos + 1 :]


def has_no_verify(subcommand: str, args: list[str]) -> bool:
    value_options = {
        "-m",
        "-F",
        "-C",
        "-c",
        "--message",
        "--file",
        "--author",
        "--date",
        "--cleanup",
        "--template",
        "--reuse-message",
        "--reedit-message",
        "--fixup",
        "--squash",
        "--trailer",
        "--pathspec-from-file",
        "--repo",
        "--receive-pack",
        "--exec",
    }
    skip_next = False
    for arg in args:
        if skip_next:
            skip_next = False
            continue
        if arg == "--":
            break
        if arg in value_options:
            skip_next = True
            continue
        if any(arg.startswith(option + "=") for option in value_options):
            continue
        if arg == "--no-verify" or arg.startswith("--no-verify="):
            return True
        if subcommand == "commit" and arg.startswith("-") and not arg.startswith("--"):
            for index, char in enumerate(arg[1:], start=1):
                if char == "n":
                    return True
                if char in {"m", "F", "C", "c"}:
                    if index == len(arg) - 1:
                        skip_next = True
                    break
    return False


def check_bash(command: str, blocks: list[str]) -> None:
    for subcommand, args in git_invocations(command):
        if has_no_verify(subcommand, args):
            flag_hint = "--no-verify 或 -n" if subcommand == "commit" else "--no-verify"
            blocks.append(
                f"拦截 git {subcommand} 的绕过验证参数：移除 {flag_hint} 后重试，让 .githooks/pre-commit 与 just check 正常执行。"
            )
    for segment in split_segments(command):
        if "src/version.blood" in segment:
            write_action = re.search(
                r"(>|tee\b|sed\s+-i|perl\s+-i|truncate\b|cp\b|mv\b|rm\b|python3?\b|\bopen\s*\()",
                segment,
            )
            restore_action = re.search(
                r"(?:^|[;&|]\s*)git\s+(?:-\S+\s+)*(?:checkout|restore)\b",
                segment.strip(),
            )
            if write_action and not restore_action:
                blocks.append(
                    "拦截手改 src/version.blood：运行 bash scripts/gen-version.sh，或发布流程设置 SKILL_MANAGER_VERSION 后由脚本生成。"
                )
        tokens = strip_wrappers(tokenize(segment))
        if not tokens:
            continue
        if tokens[0] == "skill-manager":
            blocks.append(
                '拦截裸调全局 skill-manager：改用 H=".agents/skills/verify-skill-manager/scripts/control-skill-manager"，再执行 "$H" cli -- <args...> 或 "$H" tty-run -- <args...>。'
            )
        if tokens[0] == "killall" or (
            tokens[0] == "pkill"
            and any(
                arg in {"-f", "--full"}
                or (arg.startswith("-") and not arg.startswith("--") and "f" in arg[1:])
                for arg in tokens[1:]
            )
        ):
            blocks.append(
                "拦截 pkill -f/killall：使用 .agents/skills/verify-skill-manager/scripts/control-skill-manager cleanup，或 tmux -S <sandbox>/tmux.sock kill-server 清理当前实例。"
            )


def check_edit(path: str, blocks: list[str]) -> None:
    target = Path(path)
    if not target.is_absolute():
        target = ROOT / target
    if target.resolve() != (ROOT / "src/version.blood").resolve():
        return
    blocks.append(
        "拦截手改 src/version.blood：运行 bash scripts/gen-version.sh，或发布流程设置 SKILL_MANAGER_VERSION 后由脚本生成。"
    )


def load_stdin_actions() -> list[tuple[str, str]]:
    data = sys.stdin.read()
    if not data.strip():
        return []
    try:
        payload = json.loads(data)
    except json.JSONDecodeError:
        return [("bash", data)]
    actions: list[tuple[str, str]] = []
    sources = []
    if isinstance(payload, dict):
        if isinstance(payload.get("tool_input"), dict):
            sources.append(payload["tool_input"])
        sources.append(payload)
    for source in sources:
        if "command" in source and isinstance(source["command"], str):
            actions.append(("bash", source["command"]))
        for key in ("file_path", "path"):
            if key in source and isinstance(source[key], str):
                actions.append(("edit", source[key]))
    return actions


def main() -> int:
    parser = argparse.ArgumentParser(description="Agent tool-call guard")
    parser.add_argument("--bash", dest="bash_command")
    parser.add_argument("--edit", dest="edit_path")
    args = parser.parse_args()

    actions: list[tuple[str, str]] = []
    if args.bash_command is not None:
        actions.append(("bash", args.bash_command))
    if args.edit_path is not None:
        actions.append(("edit", args.edit_path))
    if not actions:
        actions.extend(load_stdin_actions())

    blocks: list[str] = []
    for action, value in actions:
        if action == "bash":
            check_bash(value, blocks)
        elif action == "edit":
            check_edit(value, blocks)

    if blocks:
        for block in dict.fromkeys(blocks):
            print(block, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
