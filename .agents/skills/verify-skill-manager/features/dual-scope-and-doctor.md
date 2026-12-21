# Dual scope and doctor

双作用域模型用 `--global` 在用户主目录复用与项目一致的声明和链接机制，共享源缓存；同名同 `(repo, path)` 为良性重叠（`⊕`），不同 repo 或 path 为冲突（`⚠`）。`doctor` 提供离线只读全景诊断。

## Sub-features

`global-scope-and-hoist`、`cross-scope-benign-overlap`、`cross-scope-conflict-reject`、`home-cwd-is-global`、`doctor-panoramic-checks`。

## How to get to it (user POV)

`skill-manager --global enable|disable|sync|list`（`--global` 可后置）、`skill-manager --global` 全局看板、在 `$HOME` 直接运行，以及 `skill-manager doctor`。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（`--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 缓存已含 `acme/alpha` 与 `acme/beta`，项目与全局声明为空；`SANDBOX="/tmp/skill-manager-verify-$VERIFY_SM_RUN_ID"`。

- **全局启用与位置提升。** 运行 `enable --global acme/alpha shared`，再运行 `list --global` 与 `"$H" cli --cwd home -- list` 对比一致，确认全局轨不含 `enabled_globally`。
- **良性重叠与跨源冲突。** 项目作用域启用同源同路径 `shared`，确认 JSON `enabled_globally: true`、Human 轨标 `⊕`。随后尝试项目从 `acme/beta` 启用 `shared`，确认退出 1 且提示全局禁用命令；反向从全局启用 `acme/alpha` 的 `shared` 也被拒并提示项目禁用命令。
- **全局看板反向标记。** 运行 `tui-start --session gboard -- --global`，确认可见 `Skills (global scope)` 与 `⚠ shared`/`⊕ shared`，`C-c` 取消退出 1。
- **`doctor --global` 拒绝。** 运行 `"$H" cli --evidence dual-scope-and-doctor/doctor-global-reject.json -- doctor --global`，确认退出 2 的用法错误。
- **预存冲突、双轨告警与五类诊断。** 向沙箱全局声明手工写入与项目不同源的 `shared`，运行 `list` 双轨，确认 JSON `enabled_globally`/`global_conflict` 与顶层 `warnings`、Human `Warning:` 与 `⚠` 图例。再构造 `unlinked`、`broken_link`、`orphan_link` 与 `head_drift`，运行 `doctor`，确认五个问题码均出现且只读（前后 `inspect` 除 `timestamp` 外一致）。

## Gotchas

- `doctor` 即使检出问题也退出 0；判定问题看 `data.problems` 或 Human 输出是否 `No problems found.`。
- 预存跨作用域冲突不会让 `list`/`sync` 硬失败，只在 `list` 告警；`enable` 与看板提交会拒绝新增冲突。
- 反向跨源冲突检查只检查当前 cwd 项目，不扫描磁盘上其他项目。
- 构造 `head_drift` 手动拉取缓存时须同时隔离沙箱 `HOME`、`XDG_CONFIG_HOME`、`GIT_CONFIG_NOSYSTEM=1` 并清除 `GIT_CONFIG_GLOBAL`，以命中本地 `insteadOf`。后续复跑其他功能前须 `"$H" reset --reseed`。
