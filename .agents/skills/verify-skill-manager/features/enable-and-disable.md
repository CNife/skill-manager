# Enable and disable

启用与禁用同时提供脚本友好的批量非交互接口和终端交互式 picker：`enable` 自动克隆缺失源、整批原子校验且从不拉取已缓存源；`disable` 宽松跳过未启用项并清理受管链接。

## Sub-features

`enable-batch-autoclone`、`enable-batch-atomic-fail`、`enable-repoless-and-all`、`disable-batch-lenient`、`enable-disable-interactive-tty`、`interactive-non-tty-reject`。

## How to get to it (user POV)

批量：`skill-manager enable <owner/repo> <name>...`、`skill-manager enable <name>...`、`skill-manager disable <name>...`。交互：终端无参运行 `skill-manager enable` 或 `skill-manager disable`。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（`--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 沙箱处于干净空态（跑过其他功能先 `"$H" reset --reseed`）。

- **空项目无参 `disable`。** 运行 `"$H" cli --evidence enable-and-disable/disable-empty.json -- disable`，确认空成功且不触发 TTY 检查。
- **冷启动批量启用、幂等与原子失败。** 运行 `"$H" cli --evidence enable-and-disable/enable-batch.json -- enable acme/alpha read write`，确认自动克隆并创建链接；重复启用 `read` 确认 `already_enabled` 且无 `data.sync`；运行 `enable acme/alpha shared nonexistent`，确认退出 1 且 `inspect` 显示声明未部分写入。
- **缓存不拉取与 `--all`。** 运行 `"$H" push-upstream acme/alpha upstream-new --description "Added after cache"`，再启用 `upstream-new` 应退出 1（未拉取）。隐藏技能 `secret` 默认被拒并提示 `--all`；加 `--all` 可启用 `secret` 与 `internal-tool`。
- **非 TTY 拒绝与无 repo 解析。** 非 TTY 无参 `enable` 与非空项目无参 `disable` 返回退出 1 的 JSON 错误。先添加 `acme/beta`；`enable shared` 因多源歧义被拒，`enable review` 唯一命中成功，随后 `disable review` 清理。
- **交互式两步 `enable` 与 `disable`。** 用 `tui-start --session en -- enable`、`tui-wait`/`tui-capture`/`tui-send` 依次走 `Select source` → `Enable skills`，过滤并勾选 `acme/beta` 的 `review` 后 `Enter`；再用 `--session dis -- disable` 过滤并移除 `secret`。确认退出码与最终声明。
- **第二视角核验。** 运行 `"$H" inspect --evidence enable-and-disable/final-state.json`，确认最终仅剩 `read` 与 `review`，链接一致，且 `acme/alpha` 缓存 HEAD 未推进。

## Gotchas

- `enable <repo> <name>` 已克隆的新源在批次校验失败后仍保留在缓存与 `config.json`，避免孤立缓存；声明文件不会写入。
- 空项目无参 `disable` 直接返回空成功；只有存在已声明技能时无参 `disable` 才要求 TTY。
- 交互 `enable` 已启用行显示锁定 `✓`，按 `Space` 为 no-op，不能通过 `enable` 取消启用。
- `enable` 对已缓存源不执行拉取；要看到上游新技能须先用 `source update` 或 `sync`。
- 本配方使用 `push-upstream`，下一条功能前须运行 `"$H" reset --reseed`。
