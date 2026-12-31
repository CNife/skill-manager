---
description: 验证取证契约、目录测试路由与修 Bug 先证伪流程
---

# 验证指南

本指南约束 `skill-manager` 变更的取证方式、目录测试路由与修 Bug 的先证伪闭环。

## 取证契约

每次行为变更或修复的验证证据必须包含四项：

1. **命令**：可直接复现的完整命令行与工作目录。
2. **退出码**：被测命令的真实退出码。
3. **关键输出**：命中断言的非空片段，不粘贴无关全量日志。
4. **commit SHA**：`git rev-parse HEAD` 输出的完整或短 SHA。

硬性边界：

- 必须驱动真实用户表面：非 TTY AXI TOON 轨、Human TTY 轨或交互式 Skill Board；禁止 mock 与仅凭推理。
- 单次验证绑定唯一 `VERIFY_SM_RUN_ID`，经 [.agents/skills/verify-skill-manager/SKILL.md](../../.agents/skills/verify-skill-manager/SKILL.md) 的 `control-skill-manager` 在隔离沙箱内执行。
- `--mode offline` 使用本地 bare 仓库与 `insteadOf` 替身，跳过 DNS、TLS、GitHub HTTPS 匿名克隆与 partial-clone 协商；汇报时必须标注替身边界。
- 真实远端路径使用 `--mode github` 对 `CNife/skill-manager` 自身执行，配方见 `verify-skill-manager/features/sync-and-links.md` 的 `sync-github-live` 与 `features/source-management.md` 的 `source-github-live`。
- 清理必须使用 `control-skill-manager cleanup`，禁止 `pkill -f` 或 `killall`。

## 目录测试路由

变更验证先按改动目录选择最小覆盖集，再决定是否需要全量检查：

| 改动目录 | 必跑检查 |
|---|---|
| `src/` | `blood check --all-errors`；对应 `src/*_tests.blood` 的定向测试；行为变化时补跑验证技能配方 |
| `.ael/` | `ael check --strict --depth`；`just check` |
| `.agents/skills/` | `python3 scripts/repo-lint.py`；受影响的 `verify-skill-manager` 配方 |
| `docs/`、`AGENTS.md`、`REVIEW.md` | `python3 scripts/repo-lint.py`；`just check` |
| 任意提交 | `just check` |

当前主干尚未提供 `scripts/test-plan.py`、`just test-plan`、`scripts/prove-fix.py` 与 `.github/workflows/prove.yml`；下述目录测试计划与先证伪入口在 PR 2 落地后生效。PR 1 阶段以 `blood test <target>`、`just check` 与 `scripts/repo-lint.py` 执行目录定向验证。

约定：

- 定向测试使用 `blood test <target>`，例如 `blood test skill_manager.render_tests`；不得只跑全量测试替代目标用例。
- `just check` 汇总 `blood check --all-errors`、`blood lint`、`blood test` 与 `python3 scripts/repo-lint.py`。
- 目录驱动测试计划入口为 `scripts/test-plan.py`（`just test-plan`，PR 2 提供），按改动目录输出应跑的目标与命令。

## 修 Bug 先证伪流程

修 Bug 的 PR 先复现失败，再提交修复。下列第 2 步的自动证伪工具与第 3 步的工作流在 PR 2 落地；入口落地前按第 1、3、4 步人工复现并把证据写入 PR：

1. **复现**：在修复前用真实用户表面或最小集成测试记录失败命令、退出码与关键输出，确认失败原因来自代码路径。
2. **证伪**：PR 2 落地后通过 `scripts/prove-fix.py` 验证同一用例在修复前失败、修复后通过。
3. **修复**：在分支提交修复，PR 标题必须以 `fix:` 或 `fix(<scope>):` 开头；PR 2 落地后由 `.github/workflows/prove.yml` 触发证伪步骤。
4. **回填证据**：把修复前后的命令、退出码、关键输出与 commit SHA 写入 PR 的 Validation 与 Evidence 节。

`Prove: N/A` 仅用于证伪不适用的情况（例如纯文档或配置改动、依赖外部服务无法自动复现的故障）。使用时必须在 PR 正文写明 `Prove: N/A: <原因>`，并附真实用户表面的复现证据；原因与证据缺一即视为未完成验证。

## PR 前最小验证清单

- 运行 `just check` 并通过。
- 运行受影响目录对应的定向测试与验证技能配方。
- 涉及真实远端行为时运行 `sync-github-live` 或 `source-github-live`，记录 `--mode github` 的实测输出。
- 运行 `python3 scripts/repo-lint.py`，确保机械守卫零告警。
