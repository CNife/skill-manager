---
name: verify-skill-manager
description: 验证 skill-manager 的真实用户表面（AXI 纯 TOON 非 TTY 输出轨、Human TTY 输出轨、交互式 Skill Board，以及 .skill-manager.json、符号链接与稀疏源缓存副作用）。改动功能、验收用户路径、排查回归或提交 PR 前需要可审计证据时使用。
---

# 验证 skill-manager

本技能通过本仓库构建的 Blood 原生二进制 `dist/skill-manager`（由 `just build` 产出，也可用环境变量 `SKILL_MANAGER_BIN` 显式指定）驱动真实应用，在完全隔离的临时沙箱中走完用户路径并保留证据。驱动任何功能前，先读 [features/README.md](./features/README.md) 索引，再按对应功能文件作为执行配方。

## PR 前快速真实远端冒烟

提交 PR 前需要真实 GitHub 验证时，直接按 [features/sync-and-links.md](./features/sync-and-links.md) 的 `sync-github-live` 执行：以 `--mode github` 对 `CNife/skill-manager` 自身（声明 `path: ".agents/skills/verify-skill-manager"`）做真实 HTTPS 克隆、同步与 5 项断言；源管理路径见 [features/source-management.md](./features/source-management.md) 的 `source-github-live`。两条配方均直接对 `CNife/skill-manager` 执行。

执行入口是本技能自带的可执行 helper：

```bash
H=".agents/skills/verify-skill-manager/scripts/control-skill-manager"
```

所有命令从仓库根目录运行，并通过 `--run-id <id>` 或环境变量 `VERIFY_SM_RUN_ID` 绑定同一次运行实例。

## Launch

`skill-manager` 是短命 CLI / TUI 应用，没有长期后台服务。启动分为构建工作区原生二进制与初始化隔离沙箱两步：

1. 构建工作区二进制 `dist/skill-manager`（默认执行 `just build`；显式设置 `SKILL_MANAGER_BIN` 时直接使用该路径且不构建），同时创建独立沙箱 `/tmp/skill-manager-verify-<run_id>/`、沙箱外证据目录 `/tmp/skill-manager-verify-evidence-<run_id>/`（或 `--evidence-dir <abs-path>`）以及种子源仓库：

```bash
export VERIFY_SM_RUN_ID="run-$(date +%s)"
.agents/skills/verify-skill-manager/scripts/control-skill-manager init
```

- 默认 `--mode offline`：在沙箱内种下三个带 `uploadpack.allowFilter=true` 的本地 bare Git 仓库（`acme/alpha`、`acme/beta`、`acme/root-only`），并在沙箱 `$HOME/.gitconfig` 写入 `url.file://<sandbox>/remotes/.insteadOf = https://github.com/`，使真实 `skill-manager` 与真实 `git clone --filter=blob:none --sparse` 离线确定性运行。
- 联网验证使用 `--mode github`：不写入 `insteadOf`，直接走真实 `https://github.com/CNife/skill-manager.git`，技能路径为 `.agents/skills/verify-skill-manager`。
- 二进制已存在时可附加 `--no-sync` 跳过 `just build`；显式设置 `SKILL_MANAGER_BIN` 时始终使用该二进制。

2. 隔离边界与并发规则：
   - 沙箱重写 `HOME`、`XDG_CONFIG_HOME`、`XDG_CACHE_HOME` 与工作目录 `project`，并清除宿主机 `GIT_CONFIG_GLOBAL`、启用 `GIT_CONFIG_NOSYSTEM=1`，绝不读写宿主机 `~/.skill-manager.json`、`~/.agents/skills/`、`~/.config/skill-manager/`、`~/.cache/skill-manager/` 或默认 tmux server。
   - 每个 `VERIFY_SM_RUN_ID` 拥有独立沙箱目录、独立证据目录与位于沙箱内的独立 tmux socket（`<sandbox>/tmux.sock`），支持并行运行；禁止两个并发验证共用同一个 `VERIFY_SM_RUN_ID`。

3. 就绪判定：`init` 退出码为 `0` 且输出实例元数据 JSON，随后 `Doctor` 全部检查项为 `true` 才视为就绪。

## Doctor

开始驱动前或遇到异常时，先执行只读诊断：

```bash
.agents/skills/verify-skill-manager/scripts/control-skill-manager doctor --evidence doctor.json
```

该命令核验 7 项条件并在任意一项失败时返回退出码 `1`：

1. `workspace_binary`：待测二进制是可执行文件且解析到 `<repo>/dist/skill-manager`（或显式指定的 `SKILL_MANAGER_BIN`），防止误调 PATH 上过期的全局 `~/.local/bin/skill-manager`。
2. `binary_version`：`<binary> --version` 返回码为 `0` 且输出以 `skill-manager ` 开头。
3. `isolation_and_evidence`：`home_dir`/`config_dir`/`cache_dir`/`project_dir` 全部位于沙箱内且不在真实 `$HOME` 下，且 `evidence_dir` 位于沙箱之外。
4. `git_version`：系统 `git >= 2.36`（满足 `sparse-checkout set --cone --skip-checks` 要求）。
5. `tmux_available`：`tmux` 可用于驱动 TTY 与交互式 Skill Board。
6. `offline_insteadof_seed` / `github_mode_clean_gitconfig`：offline 模式下 `git ls-remote https://github.com/acme/alpha.git HEAD` 命中种子提交；github 模式下沙箱无 `insteadOf` 配置。
7. `axi_toon_list`：在沙箱项目内以非 TTY 执行 `<binary> list`，退出码为 `0`，stdout 含 `scope:` 与 `summary:` 且不以 `{` 开头。

`doctor` 失败时不得继续驱动，直接依据失败项修复或上报。

## Drive

按表面选择对应的驱动子命令，禁止绕过 CLI 入口：

- **AXI 纯 TOON 输出轨（非 TTY stdout）**：
  ```bash
  "$H" cli --evidence <feature>/<step>.json -- <skill-manager args...>
  ```
  stdout 与 stderr 原样透传，退出码与被测命令一致（`0` 成功、`1` 业务错误或取消、`2` 用法错误）。证据文件是 helper 包装的结构化 JSON，字段包含 `command`、`exit_code`、`stdout`、`stderr` 与 `format: "toon"`；`stdout` 正文为 TOON，不按 JSON 解析。传 `--cwd home` 可模拟在 `$HOME` 运行。

- **Human 输出轨（TTY，非交互命令）**：
  ```bash
  "$H" tty-run --cols 120 --rows 36 --evidence <feature>/<step>.txt -- <skill-manager args...>
  ```
  在独立 tmux PTY 中运行命令并等待退出，捕获完整圆角表格、流式结果行与退出码；验证无色模式时加 `--no-color`，并在证据文件头对比 `has_ansi_color=True`（默认彩色）与 `has_ansi_color=False`（`NO_COLOR=1`）。

- **交互式 TUI（仅 Skill Board）**：
  ```bash
  "$H" tui-start --session board --                         # 裸 skill-manager（或 -- --global / -- --all）
  "$H" tui-wait --session board --text "Skills (project scope)"
  "$H" tui-send --session board --literal "read"            # 输入过滤词
  "$H" tui-send --session board Space                       # 发送按键（Down / Up / Space / Enter / Escape / BSpace / C-c）
  "$H" tui-wait --session board --text "unsaved +1 −0"      # 用真实屏幕文案锚点等待，禁止固定 sleep
  "$H" tui-capture --session board --evidence <feature>/checked.txt
  "$H" tui-send --session board Enter
  "$H" tui-wait-exit --session board --evidence <feature>/exit.txt
  ```
  看板打开时指针默认落在第一条技能（项目常规看板为 `read`），分组标题不可勾选；交互式 `enable` / `disable` picker 已移除，无参调用仅返回 `usage_error` 引导。

- **推动真实上游更新（offline 模式）与功能间重置**：
  ```bash
  "$H" push-upstream acme/alpha audit --description "Audit dependencies"
  "$H" reset                                                # 清空 project/home/config/cache，保留证据与上游
  ```

稳定把手以各功能文件为准：TOON 字段与表头（`scope:`、`summary:`、`skills[`、`outcomes[`、`warnings[`、`code:`）、看板提示符（`Skills (project scope)`、`Skills (global scope)`、`unsaved +N −M`）、表格节标题（`Sources`、`Skills`、`registered sources`），不依赖行号坐标或 Tab 顺序。

## Evidence

证据写入沙箱外的 `evidence_dir`（默认 `/tmp/skill-manager-verify-evidence-<run_id>/`），按 `<feature-id>/<artifact>` 组织，清理沙箱后必须完整留存。

每次功能验证均须满足以下取证标准：

1. **动作与结果成对留证**：同时保存命令/交互动作（`cli --evidence`、`tui-capture --evidence`）与终态输出（`tui-wait-exit --evidence`、`tty-run --evidence`），不只截最终屏。
2. **第二视角副作用核验**：每条会写盘的旅程之后执行只读文件系统与 Git 缓存快照：
   ```bash
   "$H" inspect --evidence <feature>/state.json
   ```
   核对 `.skill-manager.json` 内容、`.agents/skills/<name>` 是否为符号链接及其 `readlink` 目标与 `SKILL.md` 首行、`config.json` 中记录的 commit 与缓存 `HEAD` 一致，以及稀疏工作树文件集合。
3. **如实标注本地替身边界**：`--mode offline` 使用本地 `file://` bare 仓库加 `insteadOf` 作为 GitHub HTTPS 远端的本地替身。凡仅在 `offline` 模式跑过的步骤，汇报时必须标明替身跳过的真实网络环节（DNS 解析、TLS 握手、GitHub HTTPS 匿名克隆与远端 partial-clone 协商）；这些网络环节须在 `--mode github` 下对 `CNife/skill-manager` 按 `features/sync-and-links.md` 的 `sync-github-live` 实测通过后方可记为已验证。

## Cleanup

验证结束或中途迭代失败后，必须执行清理：

```bash
.agents/skills/verify-skill-manager/scripts/control-skill-manager cleanup
```

- 仅关闭当前实例的独立 tmux server（`tmux -S <sandbox>/tmux.sock kill-server`）并删除 `/tmp/skill-manager-verify-<run_id>/`；禁止使用 `pkill`、`killall` 或按进程名查杀。
- 清理绝不删除 `evidence_dir`。清理后用 `ls -la "$EVIDENCE_DIR"` 确认所有证据文件完好留存。

## Helpers

唯一 helper 为可执行脚本 `.agents/skills/verify-skill-manager/scripts/control-skill-manager`（Python 3.11+ 标准库，无第三方依赖）。所有子命令共享顶层参数 `--run-id <id>`（省略时读取 `VERIFY_SM_RUN_ID`）：

| 子命令 | 用途与关键参数 |
|---|---|
| `init [--mode offline\|github] [--evidence-dir <dir>] [--no-sync]` | 构建 `dist/skill-manager` 并初始化沙箱、证据目录及种子仓库，输出实例元数据 JSON |
| `doctor [--evidence <rel>]` | 只读检查原生二进制、版本、隔离边界、git、tmux、离线种子与 TOON `list` 输出 |
| `cli [--cwd project\|home\|<abs>] [--no-color] [--evidence <rel>] -- <args...>` | 非交互执行 `skill-manager`（AXI TOON 轨），原样透传 stdout/stderr 与退出码，证据记录 `format: "toon"` |
| `tty-run [--cwd ...] [--cols 120] [--rows 36] [--no-color] [--timeout 15] [--evidence <rel>] -- <args...>` | 在独立 tmux PTY 中执行非交互命令（Human TTY 轨） |
| `tui-start [--session main] [--cwd ...] [--cols 120] [--rows 36] [--no-color] -- <args...>` | 在独立 tmux session 启动交互式 Skill Board（`-- --global` / `-- --all`） |
| `tui-wait [--session main] --text <substr> [--timeout 10] [--evidence <rel>]` | 轮询等待屏幕出现文本锚点 |
| `tui-send [--session main] [--literal] [--delay 0.08] <keys...>` | 向 Skill Board 发送按键名或字面文本 |
| `tui-capture [--session main] [--full] [--evidence <rel>]` | 捕获当前 Skill Board 屏幕 |
| `tui-wait-exit [--session main] [--timeout 15] [--evidence <rel>]` | 等待 Skill Board 退出、捕获完整输出、关闭 session 并返回退出码 |
| `inspect [--evidence <rel>]` | 只读快照：项目/全局声明、符号链接、`config.json` 与缓存工作树文件 |
| `push-upstream <repo> <skill> [--path <rel>] [--description <desc>]` | 仅 offline 模式：向本地 bare 上游推送新增 skill 的真实提交 |
| `reset [--reseed]` | 清空沙箱工作区/配置/缓存并保留证据；`--reseed` 同步重建本地上游 |
| `cleanup` | 销毁本实例 tmux server 与沙箱目录，保留证据目录 |
