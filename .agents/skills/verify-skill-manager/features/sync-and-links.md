# Sync and links

同步根据当前作用域的 `.skill-manager.json` 幂等地克隆或拉取所需源仓库，并在 `.agents/skills/` 下创建指向源缓存的符号链接，遇已存在的外部符号链接或本地实体目录时跳过不覆写并报告 `reason`，并清理不再声明的受管链接；`list` 在非 TTY 轨输出 TOON（含 `M of N sources cached` 与 `--filter`），在 Human TTY 轨同时渲染 `Sources` 与 `Skills` 两个圆角表格。

## Sub-features

- `sync-initial-clone-link` 从 `.skill-manager.json` 推导所需源，克隆缓存并创建指向技能目录的符号链接。
- `sync-idempotent` 重复运行 `sync` 保持源 `up_to_date`、链接 `exists`，无多余变更。
- `sync-preserve-external` 遇到指向其他目标的外部符号链接或本地实体目录时跳过覆写（TOON 行 `action` 为 `skipped` 且带 `reason`，说明已有实体目录或外部软链指向何处与可执行提示），不破坏用户文件。
- `sync-upstream-pull` 上游推送新提交后，`sync` 拉取更新并推进 `config.json` 中记录的 HEAD。
- `list-dual-track` `list` 在非 TTY 输出带 `summary` 与表头的 TOON，在 TTY 输出带 `Sources`/`Skills` 圆角表格的 Human 输出并遵循 `NO_COLOR`。
- `list-filter` `list --filter <substr>` 大小写不敏感子串匹配 `name`/`repo`/`path` 并只返回匹配技能行；无命中时 TOON 输出 `0 skills match filter '<substr>'` 且 Human 输出 `No skills match filter '<substr>'.`。
- `sync-github-live` 在 `--mode github` 下对 `CNife/skill-manager` 自身（`path: ".agents/skills/verify-skill-manager"`）执行真实 HTTPS 克隆与同步，并断言链接目标、`SKILL.md`、`config.json` HEAD、稀疏工作树与非 TTY TOON 输出。

## How to get to it (user POV)

- 编辑项目根目录的 `.skill-manager.json` 并运行 `skill-manager sync`。
- 在终端运行 `skill-manager list` 查看 Human 表格，或以管道运行 `skill-manager list` 获取 TOON 文本。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（`--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 沙箱项目目录、缓存与本地上游处于干净空态（若此前执行过 `push-upstream` 或其他功能，先运行 `"$H" reset --reseed`）。
- 已知 `SANDBOX="/tmp/skill-manager-verify-$VERIFY_SM_RUN_ID"`。

- **验证空态同步与 0 字节配置错误边界。** 在空项目运行 `"$H" tty-run --evidence sync-and-links/sync-empty-tty.txt -- sync`，退出码 `0` 且输出 `Nothing to sync.`。写入 0 字节文件 `: > "$SANDBOX/project/.skill-manager.json"` 后运行 `"$H" cli --evidence sync-and-links/sync-zero-byte.json -- sync`，退出码 `1`，TOON 含 `code: config_error` 与 `error:`，消息含 `invalid JSON in`。
- **写入初始项目声明并执行首次 sync。** 向 `"$SANDBOX/project/.skill-manager.json"` 写入 `{"skills":[{"name":"read","repo":"acme/alpha","path":"skills/read"},{"name":"write","repo":"acme/alpha","path":"skills/write"}]}`。运行 `"$H" cli --evidence sync-and-links/sync-initial.json -- sync`。退出码 `0`，TOON 含 `summary: "1 source (cloned 1); 2 links (created 2)"`、表头 `sources[1]{repo,commit,action}:` 与行 `acme/alpha,<40 位 commit>,cloned`，以及表头 `links[2]{name,action,target}:` 与行 `read,created,<缓存目标路径>`、`write,created,<缓存目标路径>`。
- **验证幂等重跑（TOON 与 Human 流式双轨）。** 再次运行 `"$H" cli --evidence sync-and-links/sync-repeat.json -- sync`，退出码 `0`，TOON 含 `summary: "1 source (up_to_date 1); 2 links (exists 2)"`、`acme/alpha,<40 位 commit>,up_to_date` 与 `read,exists,` / `write,exists,`。再运行 `"$H" tty-run --evidence sync-and-links/sync-repeat-tty.txt -- sync`，退出码 `0`，输出含 `✓  acme/alpha  up-to-date`、`read` 与 `write` 的 `already linked` 流式结果行。
- **验证外部链接与本地目录保护。** 创建外部目录 `"$SANDBOX/ext-skill"` 与外部符号链接 `ln -s "$SANDBOX/ext-skill" "$SANDBOX/project/.agents/skills/shared"`，并创建本地实体目录 `mkdir -p "$SANDBOX/project/.agents/skills/review"`；向 `.skill-manager.json` 补入 `shared`（`acme/alpha`）与 `review`（`acme/beta`）后运行 `"$H" cli --evidence sync-and-links/sync-external.json -- sync`。退出码 `0`，TOON 含 `summary: "2 sources (cloned 1, up_to_date 1); 4 links (exists 2, skipped 2)"`、表头 `links[4]{name,action,target,reason}:`，以及链接行 `shared,skipped,<缓存目标路径>,external symlink points to ...` 与 `review,skipped,<缓存目标路径>,existing directory at ...`（`reason` 同时含 `skill-manager sync` 可执行提示）。
- **验证上游更新拉取。** 运行 `"$H" push-upstream acme/alpha audit --description "Audit dependencies"` 推送新提交，再运行 `"$H" cli --evidence sync-and-links/sync-pull.json -- sync`。退出码 `0`，TOON 含 `summary: "2 sources (updated 1, up_to_date 1); 4 links (exists 2, skipped 2)"`、表头 `sources[2]{repo,commit,action,old_commit}:` 与行 `acme/alpha,<新 40 位 commit>,updated,<旧 40 位 commit>`（`acme/beta` 行末为 `null`）。
- **第二视角核验文件系统副作用。** 运行 `"$H" inspect --evidence sync-and-links/after-sync-state.json`。核对 `project_links`：`read` 与 `write` 符号链接解析指向缓存内对应技能目录且 `skill_md_first_line` 为 `"---"`；`shared` 仍指向 `"$SANDBOX/ext-skill"`；`review` 为非符号链接（`is_symlink: false`、`exists: true`）；`global_config.sources["acme/alpha"].commit` 等于 `cached_repos["acme/alpha"].head` 且 `worktree_files` 新增 `skills/audit/SKILL.md`。
- **核验 list 双输出轨与 `NO_COLOR`。** 运行 `"$H" cli --evidence sync-and-links/list-toon.json -- list --fields name,link,repo,path,enabled_globally`，退出码 `0`，TOON 含 `summary: "4 skills (linked 2, broken 0, external 1, unlinked 1), 2 of 2 sources cached"`、表头 `skills[4]{name,link,repo,path,enabled_globally}:`，以及行 `read,linked,acme/alpha,skills/read,false`、`write,linked,acme/alpha,skills/write,false`、`shared,external,acme/alpha,skills/shared,false`、`review,unlinked,acme/beta,skills/review,false`。再运行 `"$H" tty-run --evidence sync-and-links/list-tty.txt -- list` 与 `"$H" tty-run --no-color --evidence sync-and-links/list-tty-nocolor.txt -- list`，两者退出码均为 `0` 且包含 `Sources` 与 `Skills` 两个圆角表格；核对证据文件头中前者 `has_ansi_color=True`、后者 `has_ansi_color=False`。
- **验证 `list --filter`、截断 help 与 `doctor` 降噪。** 运行 `"$H" cli --evidence sync-and-links/list-filter.json -- list --filter READ`，退出码 `0`，只返回行 `read,linked,acme/alpha,skills/read,false` 且 `summary` 技能数为 `1`；再运行 `"$H" cli --evidence sync-and-links/doctor-info.json -- doctor`，`unmanaged_link` 或 `orphan_source_registered` 的 `severity` 为 `info`，`doctor --strict` 在仅有 `info` 问题时退出码为 `0`。
- **真实 GitHub HTTPS 克隆与同步（需外网，单独实例）。** 导出新 `VERIFY_SM_RUN_ID="live-$(date +%s)"` 并重设 `SANDBOX="/tmp/skill-manager-verify-$VERIFY_SM_RUN_ID"`，运行 `"$H" init --mode github --no-sync` 与 `"$H" doctor`（要求 `"ok": true`）。向 `"$SANDBOX/project/.skill-manager.json"` 写入 `{"skills":[{"name":"verify-skill-manager","repo":"CNife/skill-manager","path":".agents/skills/verify-skill-manager"}]}`，运行 `"$H" cli --evidence sync-and-links/sync-github-live.json -- sync`（退出码 `0`）与 `"$H" inspect --evidence sync-and-links/sync-github-live-state.json`。逐项断言：
  1. 符号链接 `"$SANDBOX/project/.agents/skills/verify-skill-manager"` 解析目标等于缓存技能目录 `"$SANDBOX/cache/skill-manager/repos/CNife/skill-manager/.agents/skills/verify-skill-manager"`；
  2. 经符号链接读取 `SKILL.md` 首行为 `---`；
  3. `config.json` 中 `sources["CNife/skill-manager"].commit` 等于缓存 `HEAD`（`inspect` 的 `cached_repos["CNife/skill-manager"].head`）；
  4. 缓存 `.git` 存在且稀疏工作树包含 `.agents/skills/verify-skill-manager/SKILL.md`，不包含任何 `src/` 下文件；
  5. `sync` 证据 `stdout` 为非 TTY TOON，包含 `scope: project`、`summary:`、表头 `sources[1]{repo,commit,action}:`（含 `CNife/skill-manager` 与 `cloned`）以及表头 `links[1]{name,action,target}:`（含 `verify-skill-manager` 与 `created`）。
  结束后对该实例执行 `"$H" cleanup`。

## Gotchas

- `sync` 会清理不再声明的受管链接（`prune_managed_links`），但不会删除指向缓存外部的外部符号链接或本地实体目录；`disable <name>` 或看板取消勾选同样只清理受管链接。
- `links` 行的 `reason` 列只在存在 `skipped` 行时出现；`sync` 汇总仍按 `created`/`exists`/`updated`/`removed`/`skipped` 计数。
- `sync` 会对已声明的已缓存源执行 `git pull --ff-only`；未被引用的缓存源不会被拉取。
- 若将项目配置清空为空文件（0 字节）再运行 `sync` 或 `list`，会按配置错误处理（退出码 `1`，TOON `code: config_error`）；只有文件不存在才视为空声明集。
- `NO_COLOR` 仅去掉颜色转义序列，保留表格边框与列对齐；`tty-run` 正文剥离 ANSI 便于阅读，通过证据头 `has_ansi_color=True|False` 区分彩色与无色输出。
- `list` 的 TOON 默认字段为 `name,link,repo,path`；断言 `enabled_globally` 或 `global_conflict` 时必须通过 `--fields` 显式请求。
- 本配方会通过 `push-upstream` 推进本地上游提交，复跑或切到其他功能前须执行 `"$H" reset --reseed`。
- `sync-github-live` 依赖外网访问 GitHub；`--mode github` 实例不可使用 `push-upstream` 或 `reset --reseed`，验证结束后必须执行 `"$H" cleanup`。
