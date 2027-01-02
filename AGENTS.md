# skill-manager

项目级声明式 Agent Skill 管理工具（Blood v0.0.30 / `pkg/tui` / `pkg/terminal` / `pkg/ansi` / `just`）。

## 工作区

- **语言**：`README.md` 与 CLI 输出使用英文；开发协作（issue、PR、agent 交流）使用中文。
- **构建与校验入口**：以 `justfile`、`package.blood`、`.github/workflows/` 为准；`just check` 是唯一全量校验入口，`just setup-hooks` 启用受管 `.githooks/pre-commit`。
- **交付**：功能分支直接 `git push origin <branch>` 并创建 PR，CI 通过且潭渊批准后合并。
- **发版**：在已同步 `origin/main` 的提交上创建 annotated tag `vX.Y.Z` 并推送，由 `.github/workflows/publish.yml` 运行检查并构建 Linux `x86_64`/`arm64`、macOS `arm64` 预编译二进制，生成 `SHA256SUMS.txt` 并发布 GitHub Release。

## 子目录路由

| 路径 | 修改前必读 |
|---|---|
| `src/` | `src/AGENTS.md`（Core ↔ Surface 分层、样式真源、零死代码规范） |

## 工程红线

- Core ↔ Surface 分层以 `.ael/system.k` 为准，`ael check --strict` 是架构门禁。
- 禁止半成品、`TODO` 标记与冗余兼容层；行为变化完整落地到实现、测试、agent 文档（`GLOSSARY.md`、`.ael/system.k`、`verify-skill-manager/features/`）与验证配方。
- 修 Bug 的 PR 标题必须以 `fix:` 或 `fix(<scope>):` 开头（`.github/workflows/prove.yml` 仅识别该前缀）；证伪由 `just prove-fix [base]` 判定，仅在证伪不适用时于 PR 正文写 `Prove: N/A: <原因>` 并附真实用户表面复现证据。
- 单个 PR 聚焦单一变更，不混入无关重构。
- 人读文档（`README.md`、`LICENSE`）与代码/agent 文档禁止在同一 PR 修改，由 `human-docs-isolation` 守卫与 CI 拦截；`README.md` 必须单独开人读文档 PR。
- 验证证据必须附「命令 + 退出码 + 关键输出 + commit SHA」，使用真实用户表面，禁止 mock 与仅凭推理。

## 按需参考

| 主题 | 文档 |
|---|---|
| 业务术语 | [GLOSSARY.md](./GLOSSARY.md)（协作流程见 [docs/agents/domain.md](./docs/agents/domain.md)） |
| 架构与不变量 | [.ael/](./.ael/)（`.ael/system.k`） |
| 审查规范 | [REVIEW.md](./REVIEW.md) |
| 验证与取证 | [docs/guides/verification.md](./docs/guides/verification.md) |
| 机械守卫 | [docs/guides/repo-guards.md](./docs/guides/repo-guards.md) |
| Issue 与分类标签 | [docs/agents/issue-tracker.md](./docs/agents/issue-tracker.md)、[docs/agents/triage-labels.md](./docs/agents/triage-labels.md) |
| 真实用户表面验证 | [.agents/skills/verify-skill-manager/SKILL.md](./.agents/skills/verify-skill-manager/SKILL.md)（先读 `features/README.md`） |
