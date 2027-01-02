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
| `.ael/` | `ael check --strict`；`just check` |
| `.agents/skills/` | `python3 scripts/repo-lint.py`；受影响的 `verify-skill-manager` 配方 |
| `docs/`、`AGENTS.md`、`REVIEW.md` | `python3 scripts/repo-lint.py`；`just check` |
| 任意提交 | `just check` |

约定：

- 定向测试使用 `blood test <target>`，例如 `blood test skill_manager.render`；不得只跑全量测试替代目标用例。
- `just check` 汇总 `blood check --all-errors`、`blood lint`（含 `blood lint --dead` 死代码检查）、`blood test`、`python3 scripts/repo-lint.py` 与 `ael check --strict`。
- 目录驱动测试计划入口为 `scripts/test-plan.py`（`just test-plan [base]`），读取 `git diff --name-only <base>...HEAD` 加未提交/未跟踪改动，输出 Blood 测试目标、验证技能配方与机械检查三层必跑项；加 `--run` 自动执行路由出的检查与 `blood test`，并打印命令、退出码、通过数与当前 commit SHA 的取证摘要。

## 修 Bug 先证伪流程

修 Bug 的 PR 先复现失败，再提交修复，并由 `scripts/prove-fix.py`（`just prove-fix [base]`）与 `.github/workflows/prove.yml` 完成先证伪闭环：

1. **复现**：在修复前用真实用户表面或最小集成测试记录失败命令、退出码与关键输出，确认失败原因来自代码路径。
2. **证伪**：`scripts/prove-fix.py` 在隔离临时副本中先对改动的 `*_tests.blood` 在 HEAD 验证全绿，再把非测试源码还原至 `<base>` 重跑测试，要求出现真实断言失败；仅编译错误判为 `cannot-be-proven`，无测试改动且无 `Prove: N/A` 则直接失败。
3. **修复**：在分支提交修复，PR 标题必须以 `fix:` 或 `fix(<scope>):` 开头；`.github/workflows/prove.yml` 仅识别该前缀，并执行 base commit 中的 `scripts/prove-fix.py` 防止 PR 篡改裁判脚本。
4. **回填证据**：把修复前后的命令、退出码、关键输出与 commit SHA 写入 PR 的 Validation 与 Evidence 节。

`Prove: N/A` 仅用于证伪不适用的情况（例如纯文档或配置改动、依赖外部服务无法自动复现的故障）。使用时必须在 PR 正文写明 `Prove: N/A: <原因>`，并附真实用户表面的复现证据；原因与证据缺一即视为未完成验证。

## PR 前最小验证清单

- 运行 `just check` 并通过。
- 运行受影响目录对应的定向测试与验证技能配方。
- 涉及真实远端行为时运行 `sync-github-live` 或 `source-github-live`，记录 `--mode github` 的实测输出。
- 运行 `python3 scripts/repo-lint.py`，确保机械守卫零告警。
- 运行 `python3 scripts/repo-lint.py --base origin/main`，确认人读文档（`README.md`、`LICENSE`）未与代码/agent 文档混在同一 PR。
