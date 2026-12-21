---
name: e2e-happy-path
description: End-to-end happy-path test for skill-manager — declares the public fixture, syncs, and asserts the correct path. Run before PR.
disable-model-invocation: true
---

# E2E happy-path test for skill-manager

验证正确路径：公开 fixture 中的技能被克隆到缓存、符号链接进 `.agents/skills/`，且 `SKILL.md` 可读。bash 脚本只跑确定性流程并输出 manifest；agent 负责编排、断言与裁决。

## Preconditions

- 在 skill-manager 仓库根目录运行。
- `skill-manager` 已安装并在 PATH 上。
- 可匿名 HTTPS 访问 GitHub（fixture 为公开仓库）。

## Steps

1. 运行脚本并保存完整 stdout 与退出码：
   ```bash
   .agents/skills/e2e-happy-path/scripts/e2e-setup-sync.sh
   ```
   成功时 stdout 会以唯一一行 `E2E_MANIFEST {...}` 结束。
2. 非零退出视为 infra failure：保留 manifest 中的 `root`，汇总 stderr 或 JSON 错误包，直接按第 4 步给出 FAIL (infra)。
3. 从 `E2E_MANIFEST` 解析 `root`、`project_dir`、`xdg_config_home`、`xdg_cache_home`，全部断言以下五点（即使前面失败也继续跑完）：
   1. `$project_dir/.agents/skills/e2e-fixture` 是指向缓存 `$xdg_cache_home/skill-manager/repos/CNife/skill-manager-e2e-fixture` 的符号链接。
   2. 通过该链接读取 `SKILL.md`，首行为 `---`。
   3. `config.json` 中 `sources["CNife/skill-manager-e2e-fixture"].commit` 等于缓存仓库 `HEAD`。
   4. 缓存仓库含 `.git`。
   5. sync 输出为 `{"ok":true,...}`，且 `data.sources` 报告 `cloned`、`data.links` 报告 `e2e-fixture` 为 `created`。
4. 裁决：五点全过输出 **PASS** 并删除 `$root`；任一失败输出 **FAIL**，逐项列出证据并保留 `$root`；infra failure 输出 **FAIL (infra)** 并保留 `$root`。
