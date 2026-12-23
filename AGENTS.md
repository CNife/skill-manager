# skill-manager

项目级声明式 Agent Skill 管理工具（Blood v0.0.19 / `pkg/tui` / `pkg/terminal` / `pkg/ansi` / `just`）。

## 工作区

- **语言**：`README.md` 与 CLI 输出使用英文；开发协作（issue、PR、agent 交流）使用中文。
- **交付**：功能分支直接 `git push origin <branch>` 并创建 PR，CI 通过且潭渊批准后合并。
- **门禁**：依赖与校验入口以 `justfile`、`package.blood` 和 `.github/workflows/` 为准。
- **发版**：在已同步 `origin/main` 的提交上创建 annotated tag `vX.Y.Z` 并推送，由 `.github/workflows/publish.yml` 运行检查并构建 Linux `x86_64`/`arm64`、macOS `arm64` 预编译二进制，生成 `SHA256SUMS.txt` 并发布 GitHub Release。

## 按需参考

- **真实用户表面验证**：改动功能、验收用户路径、排查回归或提交 PR 前需要留证时，按 `.agents/skills/verify-skill-manager/SKILL.md` 及 `features/` 驱动真实 CLI/TUI；应用行为变化后用 `maintain-verification-skill` 同步功能地图。
- **端到端冒烟**：PR 前按 `.agents/skills/e2e-happy-path/SKILL.md` 运行公开 fixture 的同步与断言。
- **业务术语**：遵循 `GLOSSARY.md`（协作流程见 `docs/agents/domain.md`）。
- **架构与不变量**：以 `.ael/` 为准。
- **Issue 与分类标签**：`docs/agents/issue-tracker.md`、`docs/agents/triage-labels.md`。
