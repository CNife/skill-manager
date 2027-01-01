# Enable and disable

启用与禁用是脚本友好的批量接口：`enable` 支持自动克隆未缓存源（绝不 pull）、整批原子校验、`--all` 发现与 `--replace` 同作用域一步换源，`disable` 宽松跳过未启用项、清理受管链接并支持 `--keep-link` 仅删声明；无参调用不再打开交互式 picker，而是在所有终端形态下以 `usage_error` 拒绝并指向批处理语法与 Skill Board。

## Sub-features

- `enable-batch-autoclone` `enable <repo> <name>...` 自动克隆未缓存源、写入声明并创建链接，但不拉取已缓存源。
- `enable-batch-atomic-fail` 批次中任一技能不存在或同名冲突时，退出码 `1` 且不修改声明文件。
- `enable-name-resolution` 无 repo 参数按名称跨缓存解析；同名单源唯一命中可启用，跨源歧义退出码 `1` 并列出候选。
- `enable-repoless-and-all` `--all` 允许启用隐藏或内部技能；未传 `--all` 时仅当启用 `--all` 扫描确实命中同名隐藏或内部技能才追加 `--all` 提示。
- `enable-replace` `enable --replace` 将同作用域同名技能从旧源/路径原子替换为新源/路径并重指受管链接（`outcomes` 为 `action: replaced`，链接为 `updated`），跨作用域冲突仍以既有提示拒绝。
- `disable-batch-lenient` `disable <name>...` 清理已启用项并把未启用项记为 `not_enabled`（退出码 `0`）。
- `disable-keep-link` `disable --keep-link <name>...` 仅移除声明，保留磁盘上现有链接或目录（`link_removed: false`，`link_note` 含 `kept ... (--keep-link)`）。
- `enable-disable-no-args-usage` 无参 `enable` 与 `disable` 在非 TTY 与 TTY 下均以退出码 `2` 拒绝，非 TTY TOON 携带 `code: usage_error` 与批处理参数、Skill Board 引导 `help` 行。

## How to get to it (user POV)

- 批量启用：`skill-manager enable <owner/repo> <name>...`、`skill-manager enable <name>...` 或附加 `--all`。
- 一步换源：`skill-manager enable --replace <owner/repo> <name>...`。
- 批量禁用：`skill-manager disable <name>...`。
- 仅移除声明：`skill-manager disable --keep-link <name>...`。
- 交互式管理：在终端裸运行 `skill-manager` 打开 Skill Board（参见 [Skill board](./skill-board.md)）。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（`--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 沙箱处于干净空态（若此前执行过 `push-upstream` 或其他功能，先运行 `"$H" reset --reseed`）。

- **冷启动自动克隆并批量启用。** 运行 `"$H" cli --evidence enable-and-disable/enable-batch.json -- enable acme/alpha read write`。退出码 `0`，TOON 含 `summary: "2 skills (2 enabled, 0 already_enabled); 1 source (cloned 1); 2 links (created 2)"`、表头 `outcomes[2]{action,name,repo,path,enabled_globally}:` 与行 `enabled,read,acme/alpha,skills/read,false`、`enabled,write,acme/alpha,skills/write,false`；`sync:` 块含 `sources[1]{repo,commit,action}:` 行 `acme/alpha,<40 位 commit>,cloned` 与 `links[2]{name,action,target}:` 的 `read,created,`、`write,created,`。
- **验证幂等与原子失败。** 运行 `"$H" cli --evidence enable-and-disable/enable-idempotent.json -- enable acme/alpha read`，退出码 `0`，TOON 含 `summary: "1 skill (0 enabled, 1 already_enabled)"`、表头 `outcomes[1]{action,name,repo,path,enabled_globally}:` 与行 `already_enabled,read,acme/alpha,skills/read,false`，且不含 `sync:` 块。再运行 `"$H" cli --evidence enable-and-disable/enable-atomic-fail.json -- enable acme/alpha shared nonexistent`。退出码 `1`，TOON 含 `code: not_found` 与 `nonexistent` / `not found`。运行 `"$H" inspect --evidence enable-and-disable/after-atomic-fail-state.json`，确认 `project_config.skills` 仍只有 `read` 与 `write`，未部分写入 `shared`。
- **验证缓存不拉取不变量与 `--all` 启用隐藏/内部技能。** 推送上游新提交 `"$H" push-upstream acme/alpha upstream-new --description "Added after cache"`，运行 `"$H" cli --evidence enable-and-disable/enable-no-pull.json -- enable acme/alpha upstream-new`，退出码 `1` 且 TOON 含 `code: not_found` 与 `not found`，证明 `enable` 不拉取已缓存源。对未传 `--all` 运行 `"$H" cli --evidence enable-and-disable/enable-hidden-denied.json -- enable acme/alpha secret`，退出码 `1` 且 TOON 错误给出 `--all` 提示。再运行 `"$H" cli --evidence enable-and-disable/enable-hidden-all.json -- enable --all acme/alpha secret internal-tool`，退出码 `0`，TOON 含 `summary: "2 skills (2 enabled, 0 already_enabled); 1 source (up_to_date 1); 2 links (created 2)"`、行 `enabled,secret,acme/alpha,.hidden/secret,false` 与 `enabled,internal-tool,acme/alpha,skills/internal-tool,false`，以及两条 `created` 链接行。
- **验证无参 `enable` / `disable` 的非 TTY 拒绝与双引导。** 运行 `"$H" cli --evidence enable-and-disable/enable-non-tty.json -- enable`，退出码 `2`，TOON 含 `code: usage_error`、`interactive enable picker was removed`、帮助行 `` Run `skill-manager enable <owner/repo> <name>...` for batch enable `` 与 `` Run `skill-manager` in a TTY to use the interactive Skill Board ``。运行 `"$H" cli --evidence enable-and-disable/disable-non-tty.json -- disable`，退出码 `2`，TOON 含 `code: usage_error`、`interactive disable picker was removed`、帮助行 `` Run `skill-manager disable <name>...` for batch disable `` 与 Skill Board 引导行。
- **验证无参 `enable` / `disable` 的 TTY 拒绝。** 运行 `"$H" tty-run --evidence enable-and-disable/enable-tty.txt -- enable` 与 `"$H" tty-run --evidence enable-and-disable/disable-tty.txt -- disable`，两者退出码均为 `2`（解析层错误类型为 `usage_error`，已在非 TTY TOON 轨断言 `code:`），Human 输出含 `✗  Error:`、批处理语法 `<owner/repo> <name>...` / `<name>...` 与 `interactive enable picker was removed` / `interactive disable picker was removed`，不进入任何交互界面；Human 错误行不重复打印 TOON `help[]` 中的 Skill Board 引导，完整引导以上一配方的非 TTY TOON 为准。
- **验证无 repo 跨缓存按名解析（歧义拒绝与唯一命中）。** 先执行 `"$H" cli -- source add acme/beta`。运行 `"$H" cli --evidence enable-and-disable/enable-repoless-ambiguous.json -- enable shared`，退出码 `1`，TOON 含 `code: not_found` 与 `ambiguous across sources`，并列出 `acme/alpha:skills/shared, acme/beta:skills/shared`。再运行 `"$H" cli --evidence enable-and-disable/enable-repoless-unique.json -- enable review`，退出码 `0`，TOON 含表头 `outcomes[1]{action,name,repo,path,enabled_globally}:` 与行 `enabled,review,acme/beta,skills/review,false`；随后运行 `"$H" cli -- disable review` 清理。
- **验证批量宽松禁用与 `--all` 项的清理。** 运行 `"$H" cli --evidence enable-and-disable/disable-batch.json -- disable write internal-tool secret ghost`。退出码 `0`，TOON 含 `summary: "4 skills (3 disabled, 1 not_enabled), 3 links removed"`、表头 `outcomes[4]{action,name,repo,path,link_removed,link_note}:`，行 `disabled,write,acme/alpha,skills/write,true,removed .agents/skills/write`、`disabled,internal-tool,acme/alpha,skills/internal-tool,true,removed .agents/skills/internal-tool`、`disabled,secret,acme/alpha,.hidden/secret,true,removed .agents/skills/secret` 与 `not_enabled,ghost,null,null,null,""`。
- **第二视角核验最终状态。** 运行 `"$H" inspect --evidence enable-and-disable/final-state.json`，确认 `project_config.skills` 仅剩 `read`（`acme/alpha`），`project_links` 与之一致，且 `cached_repos["acme/alpha"].head` 仍为初始种子提交（未拉取 `upstream-new`）。
- **验证 `enable --replace` 一步换源与跨作用域保护。** 运行 `"$H" reset --reseed` 后运行 `"$H" cli -- enable acme/beta shared`，再运行 `"$H" cli --evidence enable-and-disable/replace-refused.json -- enable acme/alpha shared`，退出码 `1` 且 TOON 含 `already enabled from acme/beta:skills/shared`（该失败命令会先克隆 `acme/alpha`，下次替换复用缓存）。运行 `"$H" cli --evidence enable-and-disable/replace-ok.json -- enable --replace acme/alpha shared`，退出码 `0`，TOON 含 `summary: "1 skill (0 enabled, 1 replaced, 0 already_enabled); 1 source (up_to_date 1); 1 link (updated 1)"`、行 `replaced,shared,acme/alpha,skills/shared,false` 与 `links[1]{name,action,target}:` 行 `shared,updated,`；运行 `"$H" inspect --evidence enable-and-disable/after-replace-state.json` 确认 `project_config.skills` 仅剩 `shared`（`acme/alpha`）且链接解析到缓存内 `acme/alpha/skills/shared`。向 `"$SANDBOX/home/.skill-manager.json"` 写入全局声明 `{"skills":[{"name":"shared","repo":"acme/root-only","path":"."}]}` 后运行 `"$H" cli --evidence enable-and-disable/replace-cross-scope.json -- enable --replace acme/beta shared`，退出码 `1` 且 TOON 含 `already enabled globally from acme/root-only:.`，项目声明与链接仍为 `acme/alpha`。
- **验证 `disable --keep-link` 保留磁盘链接。** 接上一条状态，运行 `"$H" cli --evidence enable-and-disable/disable-keep-link.json -- disable --keep-link shared`，退出码 `0`，TOON 含表头 `outcomes[1]{action,name,repo,path,link_removed,link_note}:` 与行 `disabled,shared,acme/alpha,skills/shared,false,"kept .agents/skills/shared (--keep-link)"`；运行 `"$H" inspect --evidence enable-and-disable/after-keep-link-state.json` 确认 `project_config.skills` 为空而 `project_links["shared"]` 仍为指向缓存技能目录的符号链接。

## Gotchas

- `enable <repo> <name>` 克隆了新源后，即使批次校验失败（例如技能名拼错），新克隆的源仍保留并注册在 `config.json` 中（刻意避免留下孤立缓存），但 `.skill-manager.json` 不会被写入。
- `enable` 对已缓存源永远不执行 `git pull`，即使上游已推新提交也不会自动拉取；要看到上游新技能须先执行 `source update`（或对已被声明引用的源执行 `sync`）。
- `enable --replace` 只替换同作用域同名的旧声明并重指受管链接，不等于 `source update`；跨作用域不同源同名冲突即使带 `--replace` 仍拒绝整个批次。
- `disable --keep-link` 只写声明文件，不删除也不修改磁盘上的链接、实体目录或外部软链；后续 `sync`/`link` 会在声明为空时视其为受管残留并受 `>=5` 误 prune 保护约束。
- 未传 `--all` 时，只有启用 `--all` 扫描确实命中同名隐藏或内部技能，错误末尾才追加 `(hint: use --all to include hidden or internal skills)`；普通不存在的技能名不再附加该提示。
- 无参 `enable` / `disable` 不再进入交互 picker，解析阶段直接返回 `usage_error`（退出码 `2`）；交互式管理只能通过 TTY 下的 Skill Board 完成。
- Human TTY 轨的错误输出只渲染 `✗  Error: <message>`，不重复打印 TOON `help[...]` 行；批处理语法与 Skill Board 引导的完整 `help` 断言在非 TTY TOON 输出中检查。
- 本配方使用了 `push-upstream`，下一条功能前须运行 `"$H" reset --reseed`。
