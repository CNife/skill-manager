# Dual scope and doctor

双作用域模型用 `--global` 在用户主目录（`~/.skill-manager.json`、`~/.agents/skills/`）复用与项目一致的声明和链接机制（含纯离线 `--global link`），共享源缓存并区分良性同源重叠（`⊕`）与跨源冲突（`⚠`）；`doctor` 提供离线只读诊断，默认检查两个作用域与缓存一致性，`--global` 只检查全局声明、配置与缓存，问题带 `error` / `info` 严重度且 `--strict` 在存在 `error` 时返回退出码 `1`。

## Sub-features

- `global-scope-and-hoist` `--global` 可置于子命令前或后，读写 `$HOME/.skill-manager.json` 与 `$HOME/.agents/skills/`。
- `cross-scope-benign-overlap` 项目与全局声明同名同源技能时，`list` 标 `⊕`、TOON `enabled_globally` 为 `true`（需 `--fields` 选择），无报错。
- `cross-scope-conflict-reject` 从不同源启用另一个作用域已启用的同名技能时，`enable` 在两个方向均退出码 `1` 并给出解决命令提示。
- `home-cwd-is-global` 在 `$HOME` 目录不带 `--global` 运行解析到全局声明与全局链接，不产生 `enabled_globally` 字段或自冲突。
- `doctor-panoramic-checks` `doctor` 离线检出 `unlinked`、`broken_link`、`orphan_link`、`head_drift`、`unmanaged_link` 与 `cross_scope_conflict`，每条问题带 `severity`（`error` / `info`）；`unmanaged_link`（指向缓存外的未声明链接）与 `orphan_source_registered` 为 `info`。
- `doctor-global-scope` `doctor --global` 只检查全局声明、配置与缓存，不读取当前目录 `./.skill-manager.json` 与 `./.agents/skills/`。
- `doctor-strict-exit` `doctor` 默认始终退出码 `0`；`doctor --strict` 在存在 `severity: error` 问题时退出码 `1`，仅有 `info` 时仍为 `0`。
- `doctor-cache-reset-fix` `doctor` 的 `cache_dirty` 与 `cache_detached_head` 修复建议指向 `skill-manager source update --reset <repo>`。
- `source-global-noop` `source list|add|remove|update|available-skills` 接受 `--global` 作为无害 no-op，并在非 TTY `warnings` 与 TTY stderr 输出 `--global is not needed for 'source <subcmd>'; sources are always shared`。

## How to get to it (user POV)

- 全局操作：`skill-manager --global enable|disable|sync|link|list` 或 `skill-manager link --global`（支持子命令后置 `--global`）。
- 全局看板：`skill-manager --global`。
- 在 `$HOME` 运行 `skill-manager list` / `sync`。
- 诊断：`skill-manager doctor` 全景检查、`skill-manager doctor --global` 仅查全局作用域、`skill-manager doctor --strict` 将 `error` 转成退出码 `1`（TTY 看分节表格，管道得 TOON）。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（`--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 沙箱已缓存 `acme/alpha` 与 `acme/beta`，且项目与全局均无声明（若此前有状态，先运行 `"$H" reset --reseed` 再 `source add` 两个源）。
- 已知 `SANDBOX="/tmp/skill-manager-verify-$VERIFY_SM_RUN_ID"`。

- **全局启用并验证 `--global` 位置提升。** 运行 `"$H" cli --evidence dual-scope-and-doctor/global-enable.json -- enable --global acme/alpha shared`。退出码 `0`，TOON 含 `scope: global`、表头 `outcomes[1]{action,name,repo,path}:` 与行 `enabled,shared,acme/alpha,skills/shared`（全局作用域不输出 `enabled_globally` 列），以及 `links[1]{name,action,target}:` 的 `shared,created,`。运行 `"$H" cli --evidence dual-scope-and-doctor/global-list.json -- list --global`，退出码 `0`，TOON 含 `scope: global`、表头 `skills[1]{name,link,repo,path}:` 与行 `shared,linked,acme/alpha,skills/shared`，且输出不含 `enabled_globally`。在 `$HOME` 运行 `"$H" cli --cwd home --evidence dual-scope-and-doctor/home-cwd-list.json -- list`，退出码 `0`，技能行与 `--global list` 相同且不含 `enabled_globally`；`scope:` 仍报告 `project`（未传 `--global`），但声明与链接解析到全局文件，无自冲突。
- **验证同源良性重叠（`⊕`）。** 在项目作用域启用同一源的 `shared`：`"$H" cli --evidence dual-scope-and-doctor/project-overlap-enable.json -- enable acme/alpha shared`。退出码 `0`，TOON 含表头 `outcomes[1]{action,name,repo,path,enabled_globally}:` 与行 `enabled,shared,acme/alpha,skills/shared,true`。运行 `"$H" tty-run --evidence dual-scope-and-doctor/project-list-overlap-tty.txt -- list`，`global` 列显示 `⊕` 且表尾含图例 `⊕ = also enabled globally, same source`。
- **验证跨源冲突拒绝（双向）。** 运行 `"$H" cli -- disable shared`，再在项目作用域尝试从 `acme/beta` 启用 `shared`：`"$H" cli --evidence dual-scope-and-doctor/conflict-proj.json -- enable acme/beta shared`。退出码 `1`，TOON 含 `code: not_found` 与 `already enabled globally`，错误消息提示 `skill-manager --global disable shared`。反向验证：依次运行 `"$H" cli -- --global disable shared`、`"$H" cli -- enable acme/beta shared` 与 `"$H" cli --evidence dual-scope-and-doctor/conflict-global.json -- --global enable acme/alpha shared`。退出码 `1`，TOON 含 `code: not_found` 与 `already enabled in the project`，错误消息提示 `skill-manager disable shared`。
- **验证全局看板反向跨作用域标记。** 启动 `"$H" tui-start --session gboard -- --global`，等待 `"$H" tui-wait --session gboard --text "Skills (global scope)"`，捕获 `"$H" tui-capture --session gboard --evidence dual-scope-and-doctor/global-board.txt`，确认可见 `⚠ shared`（`acme/alpha` 组）与 `⊕ shared`（`acme/beta` 组）；发 `C-c` 并用 `"$H" tui-wait-exit --session gboard --evidence dual-scope-and-doctor/global-board-exit.txt` 关闭 session（预期退出码 `1`，输出含 `Cancelled.`）。
- **验证 `doctor --global` 仅检查全局作用域与 `source --global` 无害提示。** 运行 `"$H" cli --evidence dual-scope-and-doctor/doctor-global.json -- doctor --global`，退出码 `0`，TOON 仅含 `global` / `config` / `cache` 作用域的问题，不出现 `scope: project` 或 `./.skill-manager.json` 诊断；运行 `"$H" cli --evidence dual-scope-and-doctor/source-global-noop.json -- source list --global`，退出码 `0`，TOON 含 `warnings[1]{code,message}:` 与 `global_noop` 文案 `--global is not needed for 'source list'; sources are always shared`。
- **验证 `doctor --strict` 退出码门禁。** 在存在 `error` 问题的场景运行 `"$H" cli --evidence dual-scope-and-doctor/doctor-strict.json -- doctor --strict`，退出码 `1` 且 TOON 包含带 `severity=error` 的问题行；仅在存在 `info` 问题（如 `unmanaged_link`）时 `doctor --strict` 退出码仍为 `0`。
- **验证预存跨源冲突的 `list` 双轨告警与 `doctor` 全景异常。** 向 `"$SANDBOX/home/.skill-manager.json"` 手工写入冲突声明 `{"skills":[{"name":"shared","repo":"acme/alpha","path":"skills/shared"}]}`（与项目已启用的 `acme/beta` `shared` 形成预存冲突）。先运行 `"$H" cli --evidence dual-scope-and-doctor/conflict-preexisting-list.json -- list --fields name,link,repo,path,enabled_globally,global_conflict` 与 `"$H" tty-run --evidence dual-scope-and-doctor/conflict-preexisting-list-tty.txt -- list`，两者退出码均为 `0`：TOON 含 `skills[1]{name,link,repo,path,enabled_globally,global_conflict}:` 与行 `shared,linked,acme/beta,skills/shared,true,true`，并含 `warnings[1]{code,message}:` 与 `global_conflict` 告警；Human 轨输出 `Warning:`、`global` 列标 `⚠` 与双符号图例。再向 `"$SANDBOX/project/.skill-manager.json"` 写入 `{"skills":[{"name":"shared","repo":"acme/beta","path":"skills/shared"},{"name":"read","repo":"acme/alpha","path":"skills/read"},{"name":"write","repo":"acme/alpha","path":"skills/write"}]}`，在项目 `.agents/skills/` 构造断链 `ln -s "$SANDBOX/cache/skill-manager/repos/acme/alpha/skills/nonexistent" "$SANDBOX/project/.agents/skills/read"`（`broken_link`）与孤立链接 `ln -s "$SANDBOX/cache/skill-manager/repos/acme/alpha/skills/read" "$SANDBOX/project/.agents/skills/orphan-read"`（`orphan_link`），并通过 `"$H" push-upstream acme/alpha extra-doc --description "Trigger head drift"` 与沙箱隔离拉取 `HOME="$SANDBOX/home" XDG_CONFIG_HOME="$SANDBOX/config" GIT_CONFIG_NOSYSTEM=1 env -u GIT_CONFIG_GLOBAL git -C "$SANDBOX/cache/skill-manager/repos/acme/alpha" pull --quiet --ff-only` 制造缓存前移（`head_drift`；此时项目 `write` 与全局 `shared` 同时触发不同修复命令的 `unlinked`）。运行 `"$H" inspect --evidence dual-scope-and-doctor/before-doctor-state.json`、`"$H" cli --evidence dual-scope-and-doctor/doctor-problems.json -- doctor` 与 `"$H" tty-run --evidence dual-scope-and-doctor/doctor-problems-tty.txt -- doctor`。两者默认退出码 `0`；TOON 含 `summary: "6 problems (broken_link: 1, unlinked: 2, orphan_link: 1, cross_scope_conflict: 1, head_drift: 1)"`、表头 `problems[6]{code,scope,severity,message,fix,name,repo,path}:`，并包含 `broken_link`、两条 `unlinked`（项目 `skill-manager sync` 与全局 `skill-manager --global sync`）、`orphan_link`、`cross_scope_conflict` 与 `head_drift`，各行 `severity` 为 `error`；Human 输出按问题数从高到低分节，首节 `unlinked  (2)` 因存在两种修复方案渲染四列表（`severity`/`scope`/`detail`/`fix`，不出现 `fix: skill-manager --global sync` 表尾），其余单方案分节为三列表并带表尾 `fix:` 建议。
- **第二视角核验诊断只读。** 运行 `"$H" inspect --evidence dual-scope-and-doctor/after-doctor-state.json`，对照 `before-doctor-state.json`（除 `timestamp` 外完全一致），确认 `doctor` 未修改任何声明、链接或缓存文件。
- **验证 `doctor` 缓存修复建议指向 `--reset` 与 `--global link` 零态。** 运行 `"$H" cli --evidence dual-scope-and-doctor/global-link-empty.json -- link --global`，退出码 `0`，TOON 含 `scope: global`、`summary: nothing to link` 与 `links: 0 links`。运行 `"$H" reset --reseed` 后运行 `"$H" cli -- source add acme/alpha`，向项目 `.skill-manager.json` 写入 `{"skills":[{"name":"read","repo":"acme/alpha","path":"skills/read"}]}` 并运行 `"$H" cli -- sync`；向缓存 `"$SANDBOX/cache/skill-manager/repos/acme/alpha/skills/read/SKILL.md"` 写入脏改动后运行 `"$H" cli --evidence dual-scope-and-doctor/doctor-dirty-fix.json -- doctor --full`，`cache_dirty` 行的 `fix` 含 `Inspect local edits in` 与 `skill-manager source update --reset acme/alpha`；运行 `git -C "$SANDBOX/cache/skill-manager/repos/acme/alpha" checkout --detach` 后运行 `"$H" cli --evidence dual-scope-and-doctor/doctor-detached-fix.json -- doctor --full`，`cache_detached_head` 行的 `fix` 含 `skill-manager source update --reset acme/alpha`；执行 `"$H" cli -- source update --reset acme/alpha` 后 `doctor --strict` 退出码恢复为 `0`。

## Gotchas

- `doctor` 默认即使检出问题也返回退出码 `0`（属于只读诊断报告，不是执行失败）；`--strict` 仅在存在 `severity: error` 问题时返回退出码 `1`，`info` 问题不影响退出码。断言是否有问题必须检查 TOON 的 `summary` / `problems` 或 Human 文本是否输出 `No problems found.`。
- `doctor --global` 只解析全局声明、配置与缓存，不读取当前目录 `./.skill-manager.json` 与 `./.agents/skills/`；`source` 子命令接受 `--global` 并在 `warnings` / stderr 输出 no-op 提示。
- 反向跨源冲突检查（`--global enable`）只检查当前工作目录所在项目，不扫描磁盘上其他项目目录。
- 预存的跨源冲突（手工编辑 `.skill-manager.json` 造成）不会让 `list` 或 `sync` 硬失败，而是在 `list` 中标 `⚠`、在 TOON 附 `warnings[1]{code,message}:` 与 `global_conflict` 告警；`enabled_globally` 与 `global_conflict` 列默认不输出，断言时需传 `--fields name,link,repo,path,enabled_globally,global_conflict`。
- 在 `$HOME` 不带 `--global` 运行 `list` 会解析同一全局声明文件并避免自冲突，但输出 `scope:` 仍按未传 `--global` 显示 `project`；与 `--global list` 比较以技能行与链接状态为准。
- 制造 `head_drift` 时使用了 `push-upstream` 且手动拉取缓存时必须同时传入沙箱 `HOME="$SANDBOX/home"`、`XDG_CONFIG_HOME="$SANDBOX/config"`、`GIT_CONFIG_NOSYSTEM=1` 并清除 `GIT_CONFIG_GLOBAL`，以隔离宿主机 Git 配置并命中本地 `insteadOf`；后续复跑其他功能前须运行 `"$H" reset --reseed`。
- 新增的缓存修复建议验证会先 `reset --reseed` 并重建 `acme/alpha` 缓存，因此放在最后一步，不再依赖前一步的预存冲突状态。
