# Sync and links

同步按当前作用域声明幂等克隆或拉取源、创建或更新符号链接，并清理未声明的受管链接，同时保护外部链接与本地实体目录；`list` 在 JSON 与 Human 双轨输出状态。

## Sub-features

`sync-initial-clone-link`、`sync-idempotent`、`sync-preserve-external`、`sync-upstream-pull`、`list-dual-track`。

## How to get to it (user POV)

编辑项目 `.skill-manager.json` 后运行 `skill-manager sync`，或运行 `skill-manager list`。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（`--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 沙箱项目、缓存与本地上游处于干净空态；`SANDBOX="/tmp/skill-manager-verify-$VERIFY_SM_RUN_ID"`。

- **空态与 0 字节配置。** 空项目运行 `"$H" tty-run --evidence sync-and-links/sync-empty-tty.txt -- sync`，确认空态提示；写入 0 字节 `.skill-manager.json` 后运行 `"$H" cli --evidence sync-and-links/sync-zero-byte.json -- sync`，确认退出 1 的配置错误。
- **首次同步与幂等。** 写入声明 `read`/`write`（`acme/alpha`），运行 `"$H" cli --evidence sync-and-links/sync-initial.json -- sync`，再重复一次并运行 `tty-run` 留证；确认源 `cloned`→`up_to_date`、链接 `created`→`exists`，Human 轨显示已链接。
- **外部链接与本地目录保护。** 创建外部目录、外部符号链接 `shared` 与本地实体目录 `review`，补入声明后运行 `"$H" cli --evidence sync-and-links/sync-external.json -- sync`；确认两者 `action` 为 `skipped` 且未覆写。
- **上游更新与第二视角。** 运行 `"$H" push-upstream acme/alpha audit --description "Audit dependencies"`，再运行 `"$H" cli --evidence sync-and-links/sync-pull.json -- sync`；确认源 `updated`。运行 `"$H" inspect --evidence sync-and-links/after-sync-state.json`，核对链接解析目标、`SKILL.md` 首行、外部项保持、HEAD 一致与新增切片文件。
- **list 双轨与 `NO_COLOR`。** 运行 `"$H" cli --evidence sync-and-links/list-json.json -- list`，确认 JSON `data` 仅含技能条目且链接状态区分 `linked`/`external`/`unlinked`。分别以默认与 `--no-color` 运行 `tty-run --evidence .../list-tty.txt -- list`，确认两张表格与证据头 `has_ansi_color` 的差异。

## Gotchas

- `sync` 会删除未声明且指向源缓存的受管符号链接；手工从声明移除条目后，旧链接会在下一次 `sync` 被清理。外部链接与实体目录不会被删除。
- 未被引用的缓存源不会在 `sync` 中拉取；`enable` 对已缓存源也永不拉取。
- 缺失声明文件视为空声明；0 字节或损坏文件返回配置错误。
- `NO_COLOR` 仅去掉颜色转义序列，保留表格边框与列对齐。
- 本配方会通过 `push-upstream` 推进本地上游提交，复跑或切到其他功能前须执行 `"$H" reset --reseed`。
