# Skill board

裸运行 `skill-manager` 打开统一技能看板，在同一屏按源分组列出全部可用与已声明技能，同时完成启用、禁用、同名换源与取消，并在写盘前对整批变更做原子校验。

## Sub-features

`board-open-and-filter`、`board-enable-and-disable`、`board-swap-source`、`board-escape-and-cancel`、`board-all-flag`、`board-non-tty-reject`。

## How to get to it (user POV)

终端运行 `skill-manager`、`skill-manager --all` 或 `skill-manager --global`；键盘直接输入过滤，`↑`/`↓` 移动，`Space` 切换，`Enter` 提交，`Esc` 清过滤或取消，`Ctrl-C` 取消。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（`--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 沙箱处于干净空态（跑过其他功能先 `"$H" reset --reseed`）。

- **拒绝与空缓存保护。** 空缓存态非 TTY 裸运行返回退出 1 的 JSON 错误；`"$H" cli -- --all list` 返回退出 2 的用法错误；TTY 空缓存返回 `No cached repos found`。随后添加 `acme/alpha` 与 `acme/beta` 两个源缓存。
- **过滤、勾选两项并提交。** 用 `tui-start --session board1 --` 打开看板，等待 `Skills (project scope)` 并捕获初始屏；过滤 `read`、按空格勾选并等待 `unsaved +1 −0`；`Escape` 清过滤后移至 `shared` 勾选并等待 `unsaved +2 −0`；`Enter` 提交并用 `tui-wait-exit` 留证。
- **同屏禁用与同名换源。** 重新打开看板，取消勾选 `read` 后过滤 `shared`，勾选 `acme/beta` 的 `shared`，确认旧 `acme/alpha` 行自动取消且计数为 `unsaved +1 −2`；提交后运行 `"$H" inspect --evidence skill-board/after-swap-state.json`，确认声明仅剩 `shared@acme/beta`、无 `read` 链接且 `shared` 指向新缓存路径。
- **取消不写盘。** 重新打开看板，勾选一项后按空过滤下的 `Escape`，确认退出 1 且 `inspect` 显示声明未变化。
- **`--all` 与 `Ctrl-C`。** 运行 `tui-start --session board4 -- --all`，确认可见隐藏与内部技能（`acme/alpha (5)`），`C-c` 取消退出 1；在 `set -e` 脚本中捕获该非零退出码。
- **`--global` 看板。** 运行 `tui-start --session board5 -- --global`，确认可见 `Skills (global scope)` 与反向标记 `⚠`/`⊕`；直接 `Enter` 提交，确认退出 0 且输出 `No changes.`。

## Gotchas

- `Escape` 在有过滤词时仅清过滤，不退出；清空过滤后再次 `Escape` 才取消。`Ctrl-C` 无论过滤词状态都立即取消。
- 缓存为空且当前作用域无声明时，裸运行直接报 `No cached repos found`（退出 1），不进入界面。
- `--all` 仅适用于裸看板；带子命令运行返回退出 2 的用法错误。
- 看板只修改声明并为新启用项补建链接；已声明项的断链或未链接状态不会在看板提交时自动修复，须运行 `skill-manager sync`。
