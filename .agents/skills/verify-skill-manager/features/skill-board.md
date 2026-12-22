# Skill board

裸运行 `skill-manager` 打开统一技能看板，在同一屏按源分组列出全部可用与已声明技能，通过勾选框同时完成启用、禁用、同名换源与取消操作，并在写盘前对整批变更做原子校验。

## Sub-features

- `board-open-and-filter` 在 TTY 中按 Source 分节展示勾选状态，支持实时打字过滤与右侧行描述。
- `board-enable-and-disable` 勾选未声明项即启用、取消勾选已声明项即禁用，标题栏实时显示 `unsaved +N −M`。
- `board-swap-source` 勾选另一个源中的同名行时，在同一次按键中自动取消旧源的同名行，一次提交完成换源。
- `board-escape-and-cancel` 过滤词非空时按 `Esc` 仅清空过滤；过滤词为空时按 `Esc` 或 `Ctrl-C` 取消并退出码 `1`，不修改磁盘。
- `board-all-flag` `skill-manager --all` 将隐藏与内部技能纳入看板。
- `board-non-tty-reject` 在非 TTY stdout 下裸运行 `skill-manager` 退出码 `1` 并返回 JSON 错误。

## How to get to it (user POV)

- 在终端运行 `skill-manager` 打开项目看板，或 `skill-manager --all` 包含隐藏/内部技能。
- 在终端运行 `skill-manager --global` 打开全局看板。
- 键盘交互：直接输入字母过滤、`↑`/`↓`（或 `Ctrl-P`/`Ctrl-N`）移动光标、`Space` 切换勾选、`Enter` 提交、`Esc` 清过滤/取消、`Ctrl-C` 取消。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（`--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 沙箱处于干净空态（若此前有状态，先运行 `"$H" reset --reseed`）。

- **非 TTY 拒绝、`--all` 误用与空缓存保护。** 在空缓存态运行 `"$H" cli --evidence skill-board/non-tty.json --`，退出码 `1`，JSON `error.message` 含 `the skill board needs a terminal`。运行 `"$H" cli --evidence skill-board/all-with-subcmd.json -- --all list`，退出码 `2`，JSON `error.code` 为 `"usage_error"`。运行 `"$H" tty-run --evidence skill-board/empty-cache-tty.txt --`，退出码 `1`，输出含 `No cached repos found`。随后添加两个源缓存：`"$H" cli -- source add acme/alpha` 与 `"$H" cli -- source add acme/beta`。
- **打开看板、过滤并启用两项技能。** 启动 `"$H" tui-start --session board1 --`，等待 `"$H" tui-wait --session board1 --text "Skills (project scope)"`，捕获初始屏 `"$H" tui-capture --session board1 --evidence skill-board/open.txt`。确认可见 `── acme/alpha (3) ──` 与 `── acme/beta (2) ──`。输入 `"$H" tui-send --session board1 --literal "read"`，等待过滤栏锚点 `"$H" tui-wait --session board1 --text "/ read..."`，按 `Space` 勾选后等待 `"$H" tui-wait --session board1 --text "unsaved +1 −0"`。按一次 `Escape` 清空过滤（不退出），等待 `"$H" tui-wait --session board1 --text "acme/beta"`；再按 `Down` 移至 `acme/alpha` 下的 `shared`（确认描述含 `Shared skill from acme/alpha`），按 `Space` 勾选并等待 `"$H" tui-wait --session board1 --text "unsaved +2 −0"`。捕获 `"$H" tui-capture --session board1 --evidence skill-board/checked-two.txt`。按 `Enter` 提交并用 `"$H" tui-wait-exit --session board1 --evidence skill-board/commit1-exit.txt` 确认退出码 `0`、输出含 `done (+2 −0)` 与两条 `enabled` 结果行。
- **同一屏完成禁用 + 同名换源。** 重新打开看板：`"$H" tui-start --session board2 --`，等待 `"$H" tui-wait --session board2 --text "Skills (project scope)"`。过滤 `read` 并等待 `"$H" tui-wait --session board2 --text "/ read..."`，按 `Space` 取消勾选，等待 `"$H" tui-wait --session board2 --text "unsaved +0 −1"`；按 `Escape` 清过滤，等待 `"$H" tui-wait --session board2 --text "acme/beta"`。过滤 `shared` 并等待 `"$H" tui-wait --session board2 --text "/ shared..."`，下移到 `acme/beta` 的 `shared`（确认描述含 `Shared skill from acme/beta`），按 `Space`：旧的 `acme/alpha` `shared` 自动取消，标题栏更新为 `unsaved +1 −2`。捕获 `"$H" tui-capture --session board2 --evidence skill-board/swap-and-disable.txt`，按 `Enter` 提交并用 `"$H" tui-wait-exit --session board2 --evidence skill-board/commit2-exit.txt` 验证退出码 `0`。
- **第二视角核验磁盘副作用。** 运行 `"$H" inspect --evidence skill-board/after-swap-state.json`。核对 `project_config.skills` 仅含 `{"name":"shared","repo":"acme/beta","path":"skills/shared"}`，`project_links` 不含 `read`，且 `shared` 符号链接解析指向 `.../repos/acme/beta/skills/shared`。
- **验证 `Esc` 取消不写盘。** 打开看板 `"$H" tui-start --session board3 --`，等待 `"$H" tui-wait --session board3 --text "Skills (project scope)"`，勾选任意未启用项并等待 `unsaved +1 −0`，直接发 `Escape`（过滤词为空），调用 `"$H" tui-wait-exit --session board3 --evidence skill-board/cancel-exit.txt`。退出码 `1`，输出含 `Cancelled.`。再运行 `"$H" inspect --evidence skill-board/after-cancel-state.json`，确认声明未变化。
- **验证 `--all` 列出隐藏与内部技能及 `Ctrl-C` 取消。** 启动 `"$H" tui-start --session board4 -- --all`，等待 `"$H" tui-wait --session board4 --text "acme/alpha (5)"`，捕获 `"$H" tui-capture --session board4 --evidence skill-board/all-flag.txt`（可见 `internal-tool` 与 `secret`），发 `C-c` 退出并用 `"$H" tui-wait-exit --session board4 --evidence skill-board/all-cancel-exit.txt` 关闭 session（预期退出码 `1`，输出含 `Cancelled.`；在 `set -e` 脚本中须捕获该非零退出码）。
- **验证 `--global` 全局看板与无变更提交。** 启动 `"$H" tui-start --session board5 -- --global`，等待 `"$H" tui-wait --session board5 --text "Skills (global scope)"`，捕获 `"$H" tui-capture --session board5 --evidence skill-board/global-open.txt`（可见指向当前项目已声明项的反向标记 `⚠ shared` 与 `⊕ shared`），直接发 `Enter` 并用 `"$H" tui-wait-exit --session board5 --evidence skill-board/global-noop-exit.txt` 确认退出码 `0` 且输出 `No changes.`。

## Gotchas

- `Esc` 在有过滤词时只清过滤不退出，必须先清过滤再按第二次 `Esc` 才会取消退出；发 `C-c` 则无论有无过滤词都立即取消。
- 当缓存为空且当前作用域无任何声明时，裸运行 `skill-manager` 直接报 `No cached repos found`（退出码 `1`），不会进入交互界面。
- `--all` 挂在根命令时只允许用于裸 `skill-manager`（看板）；运行 `skill-manager --all list` 会报退出码 `2` 的 `usage_error`。
- 看板仅能修改声明与为新启用项补建链接；如果某已声明项在看板中显示 `link broken` 或 `not linked`，保持勾选并按 `Enter` 不会重新链接，须运行 `skill-manager sync` 修复。
