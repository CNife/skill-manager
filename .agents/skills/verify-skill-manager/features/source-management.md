# Source management

源仓库注册进共享缓存后按物化集合稀疏克隆，支持发现可用技能、拉取上游更新、移除源并验证真实 GitHub 远端路径。

## Sub-features

`source-add-sparse`、`source-add-root-full`、`source-list`、`source-available-filter`、`source-update-upstream`、`source-remove`、`source-github-live`。

## How to get to it (user POV)

终端运行 `skill-manager source add|list|available-skills|update|remove` 对应子命令。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（默认 `--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 沙箱缓存与配置为空（跑过其他功能先 `"$H" reset --reseed`）。

- **添加、幂等与整仓根技能。** 运行 `"$H" cli --evidence source-management/add-alpha.json -- source add acme/alpha`，重复一次后添加 `acme/root-only`；断言 action 为 `added`/`already_exists`。运行 `"$H" inspect --evidence source-management/after-add-state.json`，确认 `acme/alpha` 物化技能目录与根文件、排除 `docs/notes.txt`，`acme/root-only` 物化整树含 `assets/guide.txt`。
- **发现过滤。** 运行 `"$H" cli --evidence source-management/available-default.json -- source available-skills acme/alpha`，再加 `--all` 运行 `available-all.json`；确认默认跳过点目录与内部技能，`--all` 纳入它们。
- **列表双轨。** 运行 `"$H" cli --evidence source-management/source-list-json.json -- source list` 与 `"$H" tty-run --evidence source-management/source-list-tty.txt -- source list`；确认 JSON 仅含 `repo`/`commit`/`url`，Human 表格含 `HEAD`/`status`。
- **更新与移除。** 运行 `"$H" push-upstream acme/alpha audit --description "Audit dependencies"`，再运行 `"$H" cli --evidence source-management/update-alpha.json -- source update acme/alpha` 与 `available-skills`；确认新增 `audit`、`config.json` HEAD 等于缓存 HEAD 且新目录进入切片。随后 `source remove acme/root-only` 核对缓存/注册清理；对仍被引用的源运行 `source remove acme/alpha`，确认 Human 输出引用告警且项目声明保留。
- **真实 GitHub 远端。** 另起 `VERIFY_SM_RUN_ID`，运行 `"$H" init --mode github --no-sync`、`"$H" doctor`、`"$H" cli --evidence source-management/github-add.json -- source add CNife/skill-manager-e2e-fixture` 与 `"$H" inspect --evidence source-management/github-state.json`；确认缓存含 `.git` 与 `SKILL.md`，结束后 `"$H" cleanup`。

## Gotchas

- `offline` 模式通过本地 `file://` bare 仓库与 `insteadOf` 替身跳过 DNS/TLS 与 GitHub HTTPS 协商；这些网络环节须在 `--mode github` 实测。
- 缓存故意物化隐藏与内部技能目录；过滤只发生在 `available-skills`/`enable` 扫描层。
- `push-upstream` 推进本地上游后，后续依赖初始提交的配方须先 `"$H" reset --reseed`。
- 对仍被声明的源运行 `source remove` 不删除声明，会留下缺失缓存并由 `list`/`doctor` 暴露。
