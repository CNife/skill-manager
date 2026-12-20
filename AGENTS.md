# skill-manager

项目级声明式 Agent Skill 管理工具（Python 3.11+ / `uv` / `typer` / `rich` / `questionary` / `ruff` / `pytest` / `just`）。

## 工作区

- **语言**：`README.md` 与 CLI 输出使用英文；开发协作（issue、PR、agent 交流）使用中文。
- **环境与门禁**：
  - 安装依赖：`uv sync --locked --group dev`
  - 激活 pre-commit 钩子：`uv run pre-commit install`
  - 单一校验入口（本地与 CI 共用）：`just check`（含 `ruff check`、`ruff format --check`、`pytest`）；格式化用 `just format`。
- **交付**：功能分支直接 `git push origin <branch>` 并创建 PR，CI 通过且潭渊批准后合并。
- **版本与发版**：
  - 版本号由 `hatch-vcs` 从 `v*` Git tag 推导，不手改版本文件。
  - 在已同步 `origin/main` 的提交上打 annotated tag（`git tag -a vX.Y.Z -m "..."`）并 `git push origin vX.Y.Z`，触发 `.github/workflows/publish.yml` 跑 `just check`、构建、Trusted Publishing 发布 PyPI（`cnife-skill-manager`）并创建 GitHub Release。
  - 发版核对：确认 tag 提交位于 `origin/main`（`git merge-base --is-ancestor vX.Y.Z origin/main`）、`publish.yml` 成功、GitHub Release（`gh release view vX.Y.Z`）与 PyPI 最新版本一致。

## 按需参考

- 业务术语遵循 `GLOSSARY.md`（协作流程见 `docs/agents/domain.md`）。
- 架构决策、组件边界与不变量以 `.ael/` 为准（`ael map` / `ael contract <file>` / `ael check --strict --depth`）。
- Issue 管理与分类标签：`docs/agents/issue-tracker.md`、`docs/agents/triage-labels.md`（五个标签：`needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix`）。
