# Dual scope and doctor

双作用域模型用 `--global` 在用户主目录（`~/.skill-manager.json`、`~/.agents/skills/`）复用与项目一致的声明和链接机制，共享源缓存并区分良性同源重叠（`⊕`）与跨源冲突（`⚠`）；`doctor` 提供离线只读全景诊断，一次检查两个作用域与缓存一致性。

## Sub-features

- `global-scope-and-hoist` `--global` 可置于子命令前或后，读写 `$HOME/.skill-manager.json` 与 `$HOME/.agents/skills/`。
- `cross-scope-benign-overlap` 项目与全局声明同名同源技能时，`list` 标 `⊕`、JSON `enabled_globally: true`，无报错。
- `cross-scope-conflict-reject` 从不同源启用另一个作用域已启用的同名技能时，`enable` 在两个方向均退出码 `1` 并给出解决命令提示。
- `home-cwd-is-global` 在 `$HOME` 目录不带 `--global` 运行等同于全局作用域，不产生 `enabled_globally` 字段或自冲突。
- `doctor-panoramic-checks` `doctor` 拒绝 `--global`（退出码 `2`），离线检出 `unlinked`、`broken_link`、`orphan_link`、`head_drift` 与 `cross_scope_conflict`。

## How to get to it (user POV)

- 全局操作：`skill-manager --global enable|disable|sync|list` 或 `skill-manager list --global`（支持子命令后置 `--global`）。
- 全局看板：`skill-manager --global`。
- 在 `$HOME` 运行 `skill-manager list` / `sync`。
- 全景诊断：`skill-manager doctor`（TTY 看分节汇总表，管道得 JSON）。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（`--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 沙箱已缓存 `acme/alpha` 与 `acme/beta`，且项目与全局均无声明（若此前有状态，先运行 `"$H" reset` 再 `source add` 两个源）。
- 已知 `SANDBOX="/tmp/skill-manager-verify-$VERIFY_SM_RUN_ID"`。

- **全局启用并验证 `--global` 位置提升。** 运行 `"$H" cli --evidence dual-scope-and-doctor/global-enable.json -- enable --global acme/alpha shared`。退出码 `0`。运行 `"$H" cli --evidence dual-scope-and-doctor/global-list.json -- list --global`，JSON 含 `shared`（`"link":"linked"`）且**不包含** `enabled_globally` 键。在 `$HOME` 运行 `"$H" cli --cwd home --evidence dual-scope-and-doctor/home-cwd-list.json -- list`，输出与 `--global list` 一致。
- **验证同源良性重叠（`⊕`）。** 在项目作用域启用同一源的 `shared`：`"$H" cli --evidence dual-scope-and-doctor/project-overlap-enable.json -- enable acme/alpha shared`。退出码 `0`，JSON 含 `"enabled_globally":true`。运行 `"$H" tty-run --evidence dual-scope-and-doctor/project-list-overlap-tty.txt -- list`，`global` 列显示 `⊕` 且表尾含图例 `⊕ = also enabled globally, same source`。
- **验证跨源冲突拒绝（双向）。** 运行 `"$H" cli -- disable shared`，再在项目作用域尝试从 `acme/beta` 启用 `shared`：`"$H" cli --evidence dual-scope-and-doctor/conflict-proj.json -- enable acme/beta shared`。退出码 `1`，错误消息提示 `skill-manager --global disable shared`。反向验证：依次运行 `"$H" cli -- --global disable shared`、`"$H" cli -- enable acme/beta shared` 与 `"$H" cli --evidence dual-scope-and-doctor/conflict-global.json -- --global enable acme/alpha shared`。退出码 `1`，错误消息提示 `skill-manager disable shared`。
- **验证 `doctor --global` 被拒。** 运行 `"$H" cli --evidence dual-scope-and-doctor/doctor-global-reject.json -- doctor --global`。退出码 `2`，JSON `error.code` 为 `"usage_error"`。
- **制造多类异常并验证 `doctor` 全景诊断。** 向 `"$SANDBOX/home/.skill-manager.json"` 手工写入冲突声明 `{"skills":[{"name":"shared","repo":"acme/alpha","path":"skills/shared"}]}`（此时项目声明为 `acme/beta` 的 `shared`，同时全局未链接 → 触发 `cross_scope_conflict` 与 `unlinked`），再在项目 `.agents/skills/` 放一个无声明孤立链接 `ln -s "$SANDBOX/cache/skill-manager/repos/acme/alpha/skills/read" "$SANDBOX/project/.agents/skills/orphan-read"`（触发 `orphan_link`）。运行 `"$H" cli --evidence dual-scope-and-doctor/doctor-problems.json -- doctor` 与 `"$H" tty-run --evidence dual-scope-and-doctor/doctor-problems-tty.txt -- doctor`。两者退出码 `0`；JSON `data.problems` 同时包含 `cross_scope_conflict`、`unlinked` 与 `orphan_link`；Human 输出按问题数从高到低分节，每节带 `fix:` 建议。
- **第二视角核验诊断只读。** 运行 `"$H" inspect --evidence dual-scope-and-doctor/after-doctor-state.json`，确认 `doctor` 未修改任何声明、链接或缓存文件。

## Gotchas

- `doctor` 即使检出问题也返回退出码 `0`（属于只读诊断报告，不是执行失败）；断言是否有问题必须检查 JSON `data.problems` 长度或 Human 文本是否输出 `No problems found.`。
- `doctor --global` 因 `--global` 被根命令参数提升后传入，在 `doctor` 内判定为 `UsageError` 并返回退出码 `2`；在非 TTY 下同样输出单行 JSON 错误包。
- 反向跨源冲突检查（`--global enable`）只检查当前工作目录所在项目，不扫描磁盘上其他项目目录。
- 预存的跨源冲突（手工编辑 `.skill-manager.json` 造成）不会让 `list` 或 `sync` 硬失败，而是在 `list` 中标 `⚠` 并附带 `warnings: [{"code":"global_conflict",...}]`。
