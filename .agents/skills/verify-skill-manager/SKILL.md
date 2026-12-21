---
name: verify-skill-manager
description: 验证 skill-manager 的真实用户表面（CLI JSON 输出轨、Rich Human TTY 输出轨、交互式 Skill board 与 enable/disable picker，以及 .skill-manager.json、符号链接与稀疏源缓存副作用）。改动功能、验收用户路径、排查回归或提交 PR 前需要可审计证据时使用。
---

# 验证 skill-manager

通过工作区构建的 `.venv/bin/skill-manager` 在完全隔离沙箱中驱动真实 CLI/TUI 并留存证据。

入口 helper：

```bash
H=".agents/skills/verify-skill-manager/scripts/control-skill-manager"
```

命令与参数以 `control-skill-manager --help` 为准；从仓库根目录运行，用 `--run-id <id>` 或 `VERIFY_SM_RUN_ID` 绑定同一运行实例。驱动前先读 [features/README.md](./features/README.md) 索引，再按对应功能文件执行配方。

## 生命周期

1. **Launch**：`"$H" init` 默认 `--mode offline`，在系统临时目录创建独立沙箱（`home`/`config`/`cache`/`project`）与本地 bare 种子仓库，使真实 `git clone --filter=blob:none --sparse` 离线确定性运行；`--mode github` 不写本地替身，直接访问真实 GitHub；`--no-sync` 在已有 `.venv` 时跳过同步。证据目录必须位于沙箱外。就绪需 `init` 退出 0 且 `"$H" doctor` 返回 `"ok": true`。
2. **Doctor**：驱动前或异常时先运行 `doctor`，失败不得继续，按 `checks[].detail` 修复或上报。
3. **Drive**：按表面使用 helper 子命令（JSON 输出轨、Human TTY 轨、交互式 TUI 与裸看板）；禁止手写内部 Python 调用或绕过 CLI 入口。TUI 等待一律用 `tui-wait --text <anchor>`，不依赖固定 sleep 或屏幕坐标。`--cwd` 只能指向沙箱内目录。
4. **Evidence**：每次写入型旅程同时保留动作证据与终态证据；写盘后运行 `inspect` 做第二视角只读核验（声明、符号链接、`SKILL.md`、缓存 HEAD 与工作树文件）。`offline` 模式跳过 DNS/TLS 与 GitHub HTTPS 协商，未跑 `--mode github` 时不得把这些网络环节记为已验证。
5. **Cleanup**：结束后运行 `cleanup`，只关闭当前实例的独立 tmux server 并删除沙箱，严禁 `pkill`/`killall` 或按进程名查杀；证据目录必须完整留存，清理后确认证据文件仍在。

隔离边界：沙箱重写 `HOME` 与 XDG 目录及工作目录，并与宿主机 `~/.skill-manager.json`、`~/.agents/skills/`、`~/.config/skill-manager/`、`~/.cache/skill-manager/` 及默认 tmux server 完全隔离。每个 run id 使用独立沙箱、证据目录与 tmux socket；禁止两个并发验证共用同一 run id。
