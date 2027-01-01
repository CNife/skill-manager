# skill-manager 验证地图

本目录是 `skill-manager` 用户可见行为的维护真源。驱动前先读本索引，再按对应功能文件作为配方执行。

## 基线前置

- 在仓库根目录设置唯一 `VERIFY_SM_RUN_ID`，执行 `.agents/skills/verify-skill-manager/scripts/control-skill-manager init`。
- 默认构建 `dist/skill-manager`（Blood 原生二进制，`just build` 产出）；也可用环境变量 `SKILL_MANAGER_BIN` 显式指定待测二进制。
- 默认使用 `--mode offline`，在 `/tmp/skill-manager-verify-$VERIFY_SM_RUN_ID/` 下生成完全隔离的 `home`、`config`、`cache`、`project`，并种下三个本地 bare 源仓库：
  - `acme/alpha`（含常规技能 `read`、`write`、`shared`，点目录隐藏技能 `.hidden/secret`，内部技能 `skills/internal-tool`，根文件 `README.md` 及非技能噪声文件 `docs/notes.txt`）
  - `acme/beta`（含同名技能 `shared` 与常规技能 `review`）
  - `acme/root-only`（仓库根含 `SKILL.md` 及资产 `assets/guide.txt`）
- 真实 GitHub HTTPS 协议验证另建 `--mode github` 实例，对公开仓库 `CNife/skill-manager` 自身运行（声明 `path: ".agents/skills/verify-skill-manager"`，配方见 `sync-github-live` 与 `source-github-live`）。
- 执行 `.agents/skills/verify-skill-manager/scripts/control-skill-manager doctor --evidence doctor.json`，要求 `"ok": true`（包含 `dist/skill-manager` 二进制、版本前缀、隔离边界与非 TTY `list` TOON 输出校验）。
- 禁止驱动宿主机真实 `$HOME`、全局安装的 `~/.local/bin/skill-manager` 或其他并发验证实例。

## 驱动约定

- 设 `H=".agents/skills/verify-skill-manager/scripts/control-skill-manager"`；每条配方从干净沙箱基线开始（连续跑多条功能前运行 `"$H" reset` 或 `"$H" reset --reseed`）。
- 命令按字面执行，引号、顺序与 flag 不改写。
- 非交互 AXI TOON 轨走 `"$H" cli -- <args...>`；Human TTY 轨走 `"$H" tty-run -- <args...>`；交互式 Skill Board 走 `"$H" tui-start` / `tui-wait` / `tui-send` / `tui-capture` / `tui-wait-exit`。交互式 `enable` / `disable` picker 已移除。
- 等待界面就绪一律使用 `tui-wait --text <anchor>`，不依赖固定 `sleep` 或屏幕行号坐标。
- 每次变更验证后执行 `"$H" inspect --evidence <feature>/state.json` 做文件系统与缓存的第二视角只读确认；清理时绝不移除证据目录。

## 取证与跳过上报

- 同时保留动作证据与结果证据，不只保留最终屏。
- TOON 轨证据文件是 helper 包装的结构化 JSON，记录精确命令、工作目录、退出码、stdout 与 stderr，并标注 `format: "toon"`；`stdout` 正文为 TOON。
- Human TTY / Skill Board 证据记录终端尺寸、命令、退出码、交互中屏与退出后输出。
- 变更证据必须附带 `inspect` 快照，证明声明文件、符号链接目标、`SKILL.md` 可读性、`config.json` HEAD 与稀疏工作树文件集合一致。
- 达不到的入口（例如无外网时无法执行 `--mode github`）如实上报尝试过的命令与未满足的前置；不得把仅经由 `offline` 替身或其他入口跑过的路径报成已验证。

## 功能文件契约

每个功能文件以 H1 标题开头，接一段描述用户可见行为的文字，然后严格按顺序使用四个 H2：

1. `Sub-features`：短 ID 加一行行为说明。
2. `How to get to it (user POV)`：列出每个用户入口。
3. `Driving it with control-skill-manager`：以 `Preconditions:` 开头，用带标签的 bullet 把每个用户动作与确切命令、可观察结果配对。
4. `Gotchas`：会浪费或作废一次验证的陷阱。

地图只写用户路径、稳定把手、必需状态、命令和可观察证据，不写内部实现细节。

## 功能

- [Source management](./source-management.md) 覆盖 `source add|list|available-skills|update|remove`、稀疏切片与整仓物化、多源有界并行更新与字母序汇总、技能级 `changes` 摘要、部分失败隔离与显式 `--reset`、TOON 与 Human 输出，以及 `--mode github` 真实远端克隆。
- [Sync and links](./sync-and-links.md) 覆盖声明驱动 `sync`（含脏缓存部分失败跳过 prune、技能级 `changes` 摘要）、纯离线 `link` 与缺失缓存告警、上游改路径重定位提醒、`link`/`sync` 的 `--dry-run` 零写入预览、空声明 `>=5` 误 prune 保护与 `--prune-all`、链接创建与幂等、外部链接与本地目录保护、`--mode github` 真实远端冒烟，以及 `list` 的 TOON / Human 双轨输出。
- [Enable and disable](./enable-and-disable.md) 覆盖批量原子 `enable`、`--replace` 一步换源、单源与跨缓存按名解析、歧义拒绝、宽松 `disable` 与 `--keep-link`、`--all` 发现，以及无参调用在非 TTY 与 TTY 下以 `usage_error` 拒绝并给出批处理与 Skill Board 引导。
- [Skill board](./skill-board.md) 覆盖裸 `skill-manager` 的 AXI Home View（非 TTY）、未知旗标与 `--json` 拒绝、`-v`/`-V`/`--version` fast path、TTY Skill Board 的过滤/勾选/换源/取消，以及空缓存保护。
- [Dual scope and doctor](./dual-scope-and-doctor.md) 覆盖 `--global` 全局作用域（含 `link --global`）、跨作用域 `⊕` 重叠与 `⚠` 冲突拒绝、`show <name>` 双作用域全景详情，以及 `doctor` 全景一致性诊断、上游改路径重定位修复建议与缓存 `--reset` 修复建议。
