# Issue tracker: GitHub

本仓库的 issue 与 PRD 存放在 GitHub issues，使用 `gh` CLI 操作。

## Conventions

- **PRs as a request surface: no.**（外部 PR 是否视为需求由该开关控制，`/triage` 读取。）
- GitHub issues 与 PR 共用编号空间：遇到裸 `#42` 先用 `gh pr view 42`，失败再回退 `gh issue view 42`。
- 技能措辞「publish to the issue tracker」意为创建 GitHub issue；「fetch the relevant ticket」意为读取该 issue 及其评论。

## Wayfinding operations

供 `/wayfinder` 使用：**map** 是一个 issue，**child** issue 是它的 ticket。

- **Map**：单个 issue，标签 `wayfinder:map`，正文承载 Notes / Decisions-so-far / Fog。
- **Child ticket**：作为 map 的 GitHub sub-issue 关联；未启用 sub-issues 时，在 map 正文用 task list 链接，并在 child 正文顶部写 `Part of #<map>`。标签使用 `wayfinder:<type>`（`research`/`prototype`/`grilling`/`task`）；认领后分配给驱动开发者。
- **Blocking**：使用 GitHub native issue dependencies 作为规范表示；添加边时 `issue_id` 必须是 blocker 的 numeric database id（`gh api repos/<owner>/<repo>/issues/<n> --jq .id`），不是 `#number` 或 `node_id`。`issue_dependencies_summary.blocked_by` 只统计开放 blocker，作为实时闸门；不可用依赖时回退到 child 正文顶部的 `Blocked by: #<n>` 行。所有 blocker 关闭后 ticket 解锁。
- **Frontier query**：列出 map 的开放 children（sub-issues 或 task list），排除仍有开放 blocker 或有 assignee 的项；按 map 顺序取第一个。
- **Claim**：给 issue 分配当前用户，作为该 session 的首次写入。
- **Resolve**：在 issue 评论答案、关闭 issue，并把上下文指针（要点与链接）追加到 map 的 Decisions-so-far。
