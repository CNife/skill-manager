# Enable and disable

启用与禁用命令同时提供脚本友好的批量非交互接口和面向终端用户的交互式 picker：`enable` 支持自动克隆未缓存源（绝不 pull）、整批原子校验与 `--all` 发现，`disable` 宽松跳过未启用项并清理受管链接。

## Sub-features

- `enable-batch-autoclone` `enable <repo> <name>...` 自动克隆未缓存源、写入声明并创建链接，但不拉取已缓存源。
- `enable-batch-atomic-fail` 批次中任一技能不存在或同名冲突时，退出码 `1` 且不修改声明文件。
- `enable-repoless-and-all` 无 repo 参数按名称跨缓存解析；`--all` 允许启用隐藏或内部技能。
- `disable-batch-lenient` `disable <name>...` 清理已启用项并把未启用项记为 `not_enabled`（退出码 `0`）。
- `enable-disable-interactive-tty` 在 TTY 中通过两步 picker（`Select source` → `Enable skills`）与多选 `Disable skills` 完成操作，已启用项锁定显示 `✓`。
- `interactive-non-tty-reject` 在非 TTY 下不传参数调用 `enable` 或 `disable` 返回退出码 `1` 与 JSON 错误。

## How to get to it (user POV)

- 批量启用：`skill-manager enable <owner/repo> <name>...`、`skill-manager enable <name>...` 或附加 `--all`。
- 批量禁用：`skill-manager disable <name>...`。
- 交互式启用：在终端无参运行 `skill-manager enable`（或 `skill-manager enable --all`）。
- 交互式禁用：在终端无参运行 `skill-manager disable`。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（`--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 沙箱处于干净空态（若此前执行过 `push-upstream` 或其他功能，先运行 `"$H" reset --reseed`）。

- **验证空项目无参 `disable` 不触发 TTY 检查。** 在空项目运行 `"$H" cli --evidence enable-and-disable/disable-empty.json -- disable`。退出码 `0`，返回 `{"ok":true,"data":{"results":[]}}`。
- **冷启动自动克隆并批量启用。** 运行 `"$H" cli --evidence enable-and-disable/enable-batch.json -- enable acme/alpha read write`。退出码 `0`，`data.results` 两项均为 `"action":"enabled"`，`data.sync.sources[0]` 为 `acme/alpha`（`"action":"cloned"`），`data.sync.links` 创建 `read` 与 `write`。
- **验证幂等与原子失败。** 运行 `"$H" cli --evidence enable-and-disable/enable-idempotent.json -- enable acme/alpha read`，退出码 `0`，`data.results[0].action` 为 `"already_enabled"` 且不包含 `data.sync`。再运行 `"$H" cli --evidence enable-and-disable/enable-atomic-fail.json -- enable acme/alpha shared nonexistent`。退出码 `1`，JSON `error.code` 为 `"not_found"`。运行 `"$H" inspect --evidence enable-and-disable/after-atomic-fail-state.json`，确认 `project_config.skills` 仍只有 `read` 与 `write`，未部分写入 `shared`。
- **验证缓存不拉取不变量与 `--all` 启用隐藏/内部技能。** 推送上游新提交 `"$H" push-upstream acme/alpha upstream-new --description "Added after cache"`，运行 `"$H" cli --evidence enable-and-disable/enable-no-pull.json -- enable acme/alpha upstream-new`，退出码 `1`（`not_found`，证明 `enable` 不拉取已缓存源）。对未传 `--all` 运行 `"$H" cli --evidence enable-and-disable/enable-hidden-denied.json -- enable acme/alpha secret`，退出码 `1` 且错误信息提示 `--all`。再运行 `"$H" cli --evidence enable-and-disable/enable-hidden-all.json -- enable --all acme/alpha secret internal-tool`，退出码 `0` 且 `secret` 与 `internal-tool` 均成功链接。
- **验证非 TTY 拒绝交互式入口（`enable` 与非空项目 `disable`）。** 运行 `"$H" cli --evidence enable-and-disable/enable-non-tty.json -- enable`，退出码 `1`，JSON `error.message` 含 `interactive enable requires a TTY`。运行 `"$H" cli --evidence enable-and-disable/disable-non-tty.json -- disable`，退出码 `1`，JSON `error.message` 含 `interactive disable requires a TTY`。
- **验证无 repo 跨缓存按名解析（歧义拒绝与唯一命中）。** 先执行 `"$H" cli -- source add acme/beta`。运行 `"$H" cli --evidence enable-and-disable/enable-repoless-ambiguous.json -- enable shared`，退出码 `1` 且 `error.message` 含 `ambiguous across sources`。再运行 `"$H" cli --evidence enable-and-disable/enable-repoless-unique.json -- enable review`，退出码 `0` 且 `data.results[0].action` 为 `"enabled"`；随后运行 `"$H" cli -- disable review` 清理以便交互式测试重新启用。
- **验证交互式两步 `enable`（TTY）。** 启动交互 picker：`"$H" tui-start --session en -- enable`，等待第一步提示 `"$H" tui-wait --session en --text "Select source"`，捕获 `"$H" tui-capture --session en --evidence enable-and-disable/picker-step1.txt`。发送 `Down` 选中 `acme/beta` 再发 `Enter`：`"$H" tui-send --session en Down Enter`。等待第二步 `"$H" tui-wait --session en --text "Enable skills"`，输入过滤词 `"$H" tui-send --session en --literal "review"`，等待过滤栏锚点 `"$H" tui-wait --session en --text "/ review..."`，按空格勾选 `"$H" tui-send --session en Space`，捕获 `"$H" tui-capture --session en --evidence enable-and-disable/picker-step2.txt`，提交 `"$H" tui-send --session en Enter`，等待退出 `"$H" tui-wait-exit --session en --evidence enable-and-disable/picker-enable-exit.txt`。退出码 `0`，输出含 `✓  review  enabled  acme/beta:skills/review`。
- **验证批量宽松禁用与交互式禁用。** 运行 `"$H" cli --evidence enable-and-disable/disable-batch.json -- disable write internal-tool ghost`。退出码 `0`，`data.results` 中 `write` 与 `internal-tool` 为 `"disabled"`（`"link_removed":true`）、`ghost` 为 `"not_enabled"`。随后启动交互式禁用：`"$H" tui-start --session dis -- disable`，等待 `"$H" tui-wait --session dis --text "Disable skills"`，过滤 `"$H" tui-send --session dis --literal "secret"`，等待过滤栏锚点 `"$H" tui-wait --session dis --text "/ secret..."`，按 `Space` 后捕获 `"$H" tui-capture --session dis --evidence enable-and-disable/picker-disable-checked.txt`，发 `Enter` 提交并用 `"$H" tui-wait-exit --session dis --evidence enable-and-disable/picker-disable-exit.txt` 确认退出码 `0` 且 `secret` 被移除。
- **第二视角核验最终状态。** 运行 `"$H" inspect --evidence enable-and-disable/final-state.json`，确认 `project_config.skills` 仅剩 `read` 与 `review`，`project_links` 与之一致，且 `cached_repos["acme/alpha"].head` 仍为初始种子提交（未拉取 `upstream-new`）。

## Gotchas

- `enable <repo> <name>` 克隆了新源后，即使批次校验失败（例如技能名拼错），新克隆的源仍保留并注册在 `config.json` 中（刻意避免留下孤立缓存），但 `.skill-manager.json` 不会被写入。
- 在空项目下非交互运行 `disable` 且不传参数（`cli -- disable`）直接返回空成功（`{"ok":true,"data":{"results":[]}}`），不会触发 TTY 检查；只有存在已声明技能时无参 `disable` 才要求 TTY。
- 交互式 `enable` 列表里已启用的技能行显示绿底黑字 ` ✓ `（提示文案 `✓ green=project locked`）且处于锁定状态，按 `Space` 是 no-op，不能通过 `enable` 取消启用。
- `enable` 对已缓存源永远不执行 `git pull`，即使上游已推新提交也不会自动拉取；要看到上游新技能须先执行 `source update`（或对已被声明引用的源执行 `sync`）。本配方使用了 `push-upstream`，下一条功能前须运行 `"$H" reset --reseed`。
