# skill-manager

项目级声明式 Agent Skill 管理工具（Python 3.11+ / `uv` / `typer` / `rich` / `questionary` / `ruff` / `pytest` / `just`）。

## 工作区

- **语言**：`README.md` 与 CLI 输出使用英文；开发协作（issue、PR、agent 交流）使用中文。
- **交付**：功能分支直接 `git push origin <branch>` 并创建 PR，CI 通过且潭渊批准后合并。
- **门禁与发版**：依赖、校验入口与发版流程以 `justfile`、`pyproject.toml` 和 `.github/workflows/` 为准。

## 按需参考

- **真实用户表面验证**：改动功能、验收用户路径、排查回归或提交 PR 前需要留证时，按 `.agents/skills/verify-skill-manager/SKILL.md` 及 `features/` 驱动真实 CLI/TUI；应用行为变化后用 `maintain-verification-skill` 同步功能地图。
- **业务术语**：遵循 `GLOSSARY.md`（协作流程见 `docs/agents/domain.md`）。
- **架构与不变量**：以 `.ael/` 为准。
- **Issue 与分类标签**：`docs/agents/issue-tracker.md`、`docs/agents/triage-labels.md`。
