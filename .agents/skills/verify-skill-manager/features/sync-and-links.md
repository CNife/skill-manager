# Sync and links

同步根据当前作用域的 `.skill-manager.json` 幂等地克隆或拉取所需源仓库，并在 `.agents/skills/` 下创建指向源缓存的符号链接，遇已存在的外部符号链接或本地实体目录时跳过不覆写；`list` 在 JSON 轨输出声明技能与链接状态，在 Human TTY 轨同时渲染 `Sources` 与 `Skills` 两个圆角表格。

## Sub-features

- `sync-initial-clone-link` 从 `.skill-manager.json` 推导所需源，克隆缓存并创建指向技能目录的符号链接。
- `sync-idempotent` 重复运行 `sync` 保持源 `up_to_date`、链接 `exists`，无多余变更。
- `sync-preserve-external` 遇到指向其他目标的外部符号链接或本地实体目录时跳过覆写（`"action":"skipped"`），不破坏用户文件。
- `sync-upstream-pull` 上游推送新提交后，`sync` 拉取更新并推进 `config.json` 中记录的 HEAD。
- `list-dual-track` `list` 在管道输出紧凑 JSON，在 TTY 输出 Rich 圆角表格并遵循 `NO_COLOR`。

## How to get to it (user POV)

- 编辑项目根目录的 `.skill-manager.json` 并运行 `skill-manager sync`。
- 在终端运行 `skill-manager list` 查看 Human 表格，或以管道运行 `skill-manager list | jq ...` 获取 JSON。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（`--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 沙箱项目目录、缓存与本地上游处于干净空态（若此前执行过 `push-upstream` 或其他功能，先运行 `"$H" reset --reseed`）。
- 已知 `SANDBOX="/tmp/skill-manager-verify-$VERIFY_SM_RUN_ID"`。

- **验证空态同步与 0 字节配置错误边界。** 在空项目运行 `"$H" tty-run --evidence sync-and-links/sync-empty-tty.txt -- sync`，退出码 `0` 且输出 `Nothing to sync.`。写入 0 字节文件 `: > "$SANDBOX/project/.skill-manager.json"` 后运行 `"$H" cli --evidence sync-and-links/sync-zero-byte.json -- sync`，退出码 `1` 且 JSON `error.code` 为 `"config_error"`。
- **写入初始项目声明并执行首次 sync。** 向 `"$SANDBOX/project/.skill-manager.json"` 写入 `{"skills":[{"name":"read","repo":"acme/alpha","path":"skills/read"},{"name":"write","repo":"acme/alpha","path":"skills/write"}]}`。运行 `"$H" cli --evidence sync-and-links/sync-initial.json -- sync`。退出码 `0`，JSON `data.sources` 含 `acme/alpha`（`"action":"cloned"`），`data.links` 含 `read` 与 `write`（均 `"action":"created"`）。
- **验证幂等重跑（JSON 与 Human 流式双轨）。** 再次运行 `"$H" cli --evidence sync-and-links/sync-repeat.json -- sync`，退出码 `0`，`acme/alpha` 为 `"action":"up_to_date"`，`read` 与 `write` 均为 `"action":"exists"`。再运行 `"$H" tty-run --evidence sync-and-links/sync-repeat-tty.txt -- sync`，退出码 `0`，输出含 `acme/alpha` `up-to-date` 与 `read`/`write` `already linked` 流式结果行。
- **验证外部链接与本地目录保护。** 创建外部目录 `"$SANDBOX/ext-skill"` 与外部符号链接 `ln -s "$SANDBOX/ext-skill" "$SANDBOX/project/.agents/skills/shared"`，并创建本地实体目录 `mkdir -p "$SANDBOX/project/.agents/skills/review"`；向 `.skill-manager.json` 补入 `shared`（`acme/alpha`）与 `review`（`acme/beta`）后运行 `"$H" cli --evidence sync-and-links/sync-external.json -- sync`。退出码 `0`：`data.links` 中 `shared` 与 `review` 均为 `"action":"skipped"`。
- **验证上游更新拉取。** 运行 `"$H" push-upstream acme/alpha audit --description "Audit dependencies"` 推送新提交，再运行 `"$H" cli --evidence sync-and-links/sync-pull.json -- sync`。退出码 `0`，`acme/alpha` 为 `"action":"updated"` 且含 `old_commit` 与新 `commit`/`new_commit`。
- **第二视角核验文件系统副作用。** 运行 `"$H" inspect --evidence sync-and-links/after-sync-state.json`。核对 `project_links`：`read` 与 `write` 符号链接解析指向缓存内对应技能目录且 `skill_md_first_line` 为 `"---"`；`shared` 仍指向 `"$SANDBOX/ext-skill"`；`review` 为非符号链接（`is_symlink: false`、`exists: true`）；`global_config.sources["acme/alpha"].commit` 等于 `cached_repos["acme/alpha"].head` 且 `worktree_files` 新增 `skills/audit/SKILL.md`。
- **核验 list 双输出轨与 `NO_COLOR`。** 运行 `"$H" cli --evidence sync-and-links/list-json.json -- list`，确认 JSON `data` 仅含 `skills` 键（无 `sources` 键），`read` 为 `"link":"linked"`、`shared` 为 `"link":"external"`、`review` 为 `"link":"unlinked"`，每项在项目作用域均带 `"enabled_globally":false`。再运行 `"$H" tty-run --evidence sync-and-links/list-tty.txt -- list` 与 `"$H" tty-run --no-color --evidence sync-and-links/list-tty-nocolor.txt -- list`，两者退出码均为 `0` 且包含 `Sources` 与 `Skills` 两个圆角表格；核对证据文件头中前者 `has_ansi_color=True`、后者 `has_ansi_color=False`。

## Gotchas

- `sync` 是只增不删的安全默认行为：从 `.skill-manager.json` 手工移除条目不会自动删除旧符号链接，需要移除链接时使用 `skill-manager disable <name>` 或看板取消勾选。
- `sync` 会对已声明的已缓存源执行 `git pull --ff-only`；未被引用的缓存源不会被拉取。
- 若将项目配置清空为空文件（0 字节）再运行 `sync` 或 `list`，会按配置错误处理（退出码 `1`，`config_error`）；只有文件不存在才视为空声明集。
- `NO_COLOR` 仅去掉颜色转义序列，保留 Rich 表格边框与列对齐；`tty-run` 正文剥离 ANSI 便于阅读，通过证据头 `has_ansi_color=True|False` 区分彩色与无色输出。
- 本配方会通过 `push-upstream` 推进本地上游提交，复跑或切到其他功能前须执行 `"$H" reset --reseed`。
