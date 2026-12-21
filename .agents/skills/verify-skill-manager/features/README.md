# skill-manager 验证地图

本目录是 `skill-manager` 用户可见行为的维护真源。驱动前先读本索引，再按对应功能文件执行配方。

## 基线前置

- 在仓库根目录设置唯一 `VERIFY_SM_RUN_ID`，执行 helper `init`（默认 offline，种下 `acme/alpha`、`acme/beta`、`acme/root-only` 等本地源）并确认 `doctor` 返回 `"ok": true`。
- 真实 GitHub HTTPS 验证另建 `--mode github` 实例，对 `CNife/skill-manager-e2e-fixture` 运行。
- 禁止驱动宿主机真实 `$HOME`、全局安装的 `skill-manager` 或其他并发验证实例。

## 驱动约定

- 设 `H=".agents/skills/verify-skill-manager/scripts/control-skill-manager"`；每条配方从干净沙箱基线开始，连续跑多条前执行 `"$H" reset` 或 `"$H" reset --reseed`。
- 命令按字面执行，引号、顺序与 flag 不改写。JSON 轨走 `"$H" cli -- <args...>`；Human TTY 轨走 `"$H" tty-run -- <args...>`；交互式 TUI 走 `tui-start`/`tui-wait`/`tui-send`/`tui-capture`/`tui-wait-exit`。
- 等待界面就绪一律使用 `tui-wait --text <anchor>`，不依赖固定 sleep 或屏幕行号坐标。
- 每次写入型变更后执行 `"$H" inspect --evidence <feature>/state.json` 做文件系统与缓存第二视角确认；清理时绝不移除证据目录。

## 取证与跳过上报

- 同时保留动作证据与结果证据；JSON 轨记录精确命令、工作目录、退出码、stdout 与 stderr；Human TTY/TUI 记录终端尺寸、命令、退出码、交互中屏与退出后输出。
- 写盘型步骤附 `inspect` 快照，证明声明、符号链接目标、`SKILL.md` 可读性、`config.json` HEAD 与稀疏工作树文件集合一致。
- 达不到的入口（如无外网时的 `--mode github`）如实上报尝试过的命令与未满足前置；不得把仅经由 offline 替身或其他入口跑过的路径报成已验证。

## 功能

- [source-management](./source-management.md)
- [sync-and-links](./sync-and-links.md)
- [enable-and-disable](./enable-and-disable.md)
- [skill-board](./skill-board.md)
- [dual-scope-and-doctor](./dual-scope-and-doctor.md)
