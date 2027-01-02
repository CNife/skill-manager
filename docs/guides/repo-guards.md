---
description: 仓库机械守卫检查项、Git Hooks 与 Agent 前置拦截规则
---

# 机械守卫指南

本仓库的仓库级规则由零依赖 Python 3 脚本承担，入口为 `scripts/repo-lint.py`、`.githooks/pre-commit` 与 `scripts/agent-guard.py`。

## scripts/repo-lint.py

运行方式：

- 全量：`python3 scripts/repo-lint.py`（纳入 `just check` 与 CI）。
- 暂存：`python3 scripts/repo-lint.py --staged`（由 `.githooks/pre-commit` 调用）。
- 基线：`python3 scripts/repo-lint.py --base <ref>`（CI 的 PR 专属步骤校验 `<ref>...HEAD`）。
- 每条报错格式为 `path:line: [rule] 说明` 加 `fix:` 可执行修复命令。

检查项：

| 规则 | 检查内容 | 例外 |
|---|---|---|
| `agents-size` | 根 `AGENTS.md` ≤100 行，`src/AGENTS.md` ≤80 行，`REVIEW.md` ≤60 行 | 无 |
| `no-claude-md` | 仓库内禁止出现 `CLAUDE.md` | 无 |
| `docs-frontmatter` | `docs/` 下所有 `.md` 以三行 `description:` frontmatter 开头且 ≤500 行 | 无 |
| `docs-links` | 校验 `AGENTS.md`、`REVIEW.md`、`GLOSSARY.md`、`docs/**/*.md`、`.agents/skills/**/*.md` 内相对 Markdown 链接有效 | 外部 URL、锚点、代码块 |
| `root-index` | 根 `AGENTS.md` 索引覆盖全部核心入口 | 无 |
| `skill-contract` | `.agents/skills/*/` 均含 `SKILL.md`；`verify-skill-manager/features/*.md`（除 `README.md`）严格按顺序包含 `Sub-features`、`How to get to it (user POV)`、`Driving it with control-skill-manager`、`Gotchas` 四个 H2 | 无 |
| `generated-version` | `--staged` 下拦截修改 `src/version.blood` | `ALLOW_VERSION_EDIT=1` 用于发版 |
| `no-fixed-sleep` | 拦截 `.agents/skills/` 脚本与配方中的固定 `sleep` | 同行标注 `# sleep-ok: <reason>` |
| `no-compat-markers` | 拦截新增 `TODO`、`FIXME`、`HACK` 与旧 Python 工具链引用：`pyproject.toml`、`uv run`、`pytest`、`e2e-happy-path`、`skill-manager-e2e-fixture` | `AGENTS.md`、`REVIEW.md`、本文件与 `scripts/repo-lint.py` 自身 |
| `secret-and-unicode` | 拦截 `.env` / 私钥文件与零宽、双向 Unicode 控制符 | 无 |
| `no-hardcoded-ansi` | 扫描非 `src/style.blood`、非 `*_tests.blood` 的 Blood 源码，禁止裸写 `\u{1b}[`、真实 ESC 或 `paint` 硬编码 SGR 色码 | `src/style.blood` 与 `*_tests.blood` |
| `human-docs-isolation` | 禁止同一 PR 同时修改人读文档（`README.md`、`LICENSE`）与代码/agent 文档；`--staged` 校验暂存区及相对 `origin/main`（回退 `main`）的分支并集，`--base <ref>` 校验 `<ref>...HEAD`，`--no-renames` 覆盖 rename/delete 跨界 | 无 |

## .githooks/pre-commit 与 just setup-hooks

- `just setup-hooks` 执行 `git config core.hooksPath .githooks`。
- `.githooks/pre-commit` 只运行秒级检查：先执行 `python3 scripts/repo-lint.py --staged`（含暂存区与功能分支相对 `origin/main`（回退 `main`）的并集检查，拆分 commit 也会在第二个 commit 前被拦截）；暂存包含 `src/*.blood` 时再执行 `blood check --all-errors`；暂存涉及 `src/` 或 `.ael/` 时执行 `ael check --strict`。
- `.github/workflows/ci.yml` 在 `pull_request` 事件下检出 PR head 提交并执行 `python3 scripts/repo-lint.py --base "${{ github.event.pull_request.base.sha }}"`，拦截任何跨界 PR。
- 禁止用 `--no-verify` 或 `-n` 绕过钩子；完整校验由 `just check` 与 CI 兜底。

## scripts/agent-guard.py

独立可执行脚本，仓库不提交 `.claude/settings.json`。支持两种调用方式：

- 命令行参数：`python3 scripts/agent-guard.py --bash "<cmd>"`、`python3 scripts/agent-guard.py --edit <path>`。
- 标准输入 JSON：读取 `tool_input.command` 或 `tool_input.file_path`（兼容顶层 `command` / `file_path` / `path`）。

命中任意规则时退出码为 `2` 并输出修复方式：

| 拦截对象 | 修复方式 |
|---|---|
| `git commit` 带 `--no-verify` 或 `-n`，或 `git push` 带 `--no-verify` | 移除参数后重新执行，让 pre-commit 与校验运行（`git push -n` 为 dry run 不拦截） |
| 编辑 `src/version.blood` | 运行 `bash scripts/gen-version.sh`，或发布流程设置 `SKILL_MANAGER_VERSION` |
| 验证时裸调全局 `skill-manager` | 使用 `control-skill-manager` 的 `cli` / `tty-run` 子命令 |
| `pkill -f` 或 `killall` | 使用 `control-skill-manager cleanup` 或当前实例的 `tmux -S <sandbox>/tmux.sock kill-server` |

## 新增规则标准

新增机械守卫必须满足：

1. 在 `scripts/repo-lint.py` 中定义稳定规则 ID，同时支持全量模式与 `--staged` 模式。
2. 报错包含 `path:line`、规则 ID、具体违规片段与可执行的 `fix:` 命令。
3. 全量模式对仓库当前状态零误报；暂存模式只检查新增行或明确拦截的文件名。
4. 新增或调整规则时同步更新本文件与 [verification.md](./verification.md)。
5. 不引入第三方依赖、`ast-grep` 或额外解析器；统一使用 Python 3.11+ 标准库。
6. Agent 前置拦截与 Git Hook 只做前置快速拒绝，完整校验仍由 `just check` 与 CI 执行。
