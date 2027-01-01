# Sync and links

同步根据当前作用域的 `.skill-manager.json` 幂等地克隆或拉取所需源仓库（单个源失败隔离继续并跳过 prune），并在 `.agents/skills/` 下创建指向源缓存的符号链接，遇已存在的外部符号链接或本地实体目录时跳过不覆写并报告 `reason`，并清理不再声明的受管链接；纯离线 `link` 共用对账核心但不执行任何 git/网络子进程，空声明且待清理受管链接 `>=5` 时需 `--prune-all` 确认；`list` 在非 TTY 轨输出 TOON（含 `M of N sources cached` 与 `--filter`），在 Human TTY 轨同时渲染 `Sources` 与 `Skills` 两个圆角表格。

## Sub-features

- `sync-initial-clone-link` 从 `.skill-manager.json` 推导所需源，克隆缓存并创建指向技能目录的符号链接。
- `sync-idempotent` 重复运行 `sync` 保持源 `up_to_date`、链接 `exists`，无多余变更。
- `sync-preserve-external` 遇到指向其他目标的外部符号链接或本地实体目录时跳过覆写（TOON 行 `action` 为 `skipped` 且带 `reason`，说明已有实体目录或外部软链指向何处与可执行提示），不破坏用户文件。
- `sync-upstream-pull` 上游推送新提交后，`sync` 拉取更新并推进 `config.json` 中记录的 HEAD。
- `link-offline-zero-state` `link` 纯离线对账链接；声明文件缺失为零态 `summary: nothing to link`（退出码 `0`），输出与 `sync` 共享的 `links` 轨道且不含 `sources` 块。
- `link-missing-cache-best-effort` `link` 对已缓存声明正常建链，未缓存源逐条写入 `warnings`（`source_not_cached` 含 `sync` 提示）、跳过 prune 并退出码 `1`。
- `prune-guard-empty-declarations` 声明数为 `0` 且待清理受管链接 `>=5` 时，`link` 与 `sync` 以 `code: prune_refused`（退出码 `1`）拒绝并提示 `--prune-all`。
- `sync-partial-failure` `sync` 单源 pull/clone 失败记为 `action: failed`（带 `error` 与恢复命令）并继续其余源，仍对成功源建链但跳过 prune，汇总失败数并退出码 `1`。
- `list-dual-track` `list` 在非 TTY 输出带 `summary` 与表头的 TOON，在 TTY 输出带 `Sources`/`Skills` 圆角表格的 Human 输出并遵循 `NO_COLOR`。
- `list-filter` `list --filter <substr>` 大小写不敏感子串匹配 `name`/`repo`/`path` 并只返回匹配技能行；无命中时 TOON 输出 `0 skills match filter '<substr>'` 且 Human 输出 `No skills match filter '<substr>'.`。
- `link-dry-run` `link --dry-run [--global]` 零网络零写入，仅预览 `would_create` / `would_update` / `would_skip`（带 `reason`）/ `would_prune` / `unchanged` 行；空声明 `>=5` prune 保护以 `prune_refused` warning 提示且不删链接。
- `sync-dry-run` `sync --dry-run [--global]` 仅用只读 `git ls-remote <url> HEAD` 对比本地缓存 HEAD 预览 `would_update` / `would_clone` / `up_to_date` / `failed` 源行，并预览本地链接计划，不写 `config.json`、不修改缓存且不改软链。
- `path-relocation-hint` `link`/`sync` 遇声明目标路径不存在时输出 `skipped` 行，`reason` 指向同 repo 缓存中唯一新路径与 `skill-manager [--global] enable --replace <repo> <name>`；多候选列出全部路径不猜测，零候选建议 `disable` 或 `--all`。
- `sync-change-summary` `action: updated` 的源行本地执行 `git diff --name-status <old>..<new>` 并按技能目录聚合 `+N` / `~N` / `-N` 摘要（超过 3 个显示 `+N more`，纯噪音为 `no skill changes`），TOON 输出 `changes` 列，TTY 附在 updated 行尾。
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
- **验证离线 `link` 零状态、缺失缓存与零网络。** 运行 `"$H" reset --reseed` 后，在空项目运行 `"$H" cli --evidence sync-and-links/link-empty.json -- link`，退出码 `0`，TOON 含 `scope: project`、`summary: nothing to link`、`links: 0 links` 与 `help[...]` 且不含 `sources[`。向 `"$SANDBOX/project/.skill-manager.json"` 写入 `{"skills":[{"name":"read","repo":"acme/alpha","path":"skills/read"},{"name":"ghost","repo":"acme/ghost","path":"skills/ghost"}]}` 后运行 `"$H" cli --evidence sync-and-links/link-missing.json -- link`，退出码 `1`，TOON 含 `summary: 2 sources not cached`、`links: 0 links`、`warnings[2]{code,message}:` 与两条 `source_not_cached`（消息含 `skill-manager sync`），且 `"$SANDBOX/cache/skill-manager/repos"` 仍不存在（零网络、不克隆）。运行 `"$H" cli -- source add acme/alpha` 后创建受管残留链接 `ln -s "$SANDBOX/cache/skill-manager/repos/acme/alpha/skills/read" "$SANDBOX/project/.agents/skills/stale"`，再运行 `"$H" cli --evidence sync-and-links/link-partial.json -- link`，退出码 `1`，TOON 含 `links[1]{name,action,target}:` 行 `read,created,`、`summary: 1 link (created 1); 1 source not cached` 与 `acme/ghost` 告警，且 `stale` 仍为符号链接（缺失源存在时跳过 prune）。修改声明仅保留 `read` 后再次运行 `link`，退出码 `0`，`stale,removed,` 且磁盘链接已删除。
- **验证空声明 `>=5` 误 prune 保护与 `--prune-all`。** 接上一条状态（`acme/alpha` 已缓存、`read` 链接存在），向 `"$SANDBOX/project/.skill-manager.json"` 写入 `{"skills":[]}`，在 `"$SANDBOX/project/.agents/skills/"` 额外创建 4 条指向缓存内 `acme/alpha/skills/read` 的受管链接（连同 `read` 共 5 条）。运行 `"$H" cli --evidence sync-and-links/link-prune-refused.json -- link`，退出码 `1`，TOON 含 `code: prune_refused`、消息含 `--prune-all` 与 `5`，`help` 含 `skill-manager link --prune-all` 与 `skill-manager sync --prune-all`，5 条链接仍在。运行 `"$H" cli --evidence sync-and-links/link-prune-all.json -- link --prune-all`，退出码 `0`，TOON 含 `summary: 5 links (removed 5)` 且链接已清空。重建 5 条受管链接后，运行 `"$H" cli --evidence sync-and-links/sync-prune-refused.json -- sync`，退出码 `1` 且 `code: prune_refused`；再运行 `"$H" cli --evidence sync-and-links/sync-prune-all.json -- sync --prune-all`，退出码 `0`。
- **验证脏缓存 `sync` 部分失败隔离与跳过 prune。** 运行 `"$H" reset --reseed`，写入项目声明 `read`（`acme/alpha`）与 `review`（`acme/beta`）并运行 `"$H" cli -- sync`。创建受管残留链接 `ln -s "$SANDBOX/cache/skill-manager/repos/acme/alpha/skills/read" "$SANDBOX/project/.agents/skills/stale"`，向缓存文件 `"$SANDBOX/cache/skill-manager/repos/acme/alpha/skills/read/SKILL.md"` 写入脏改动，运行 `"$H" push-upstream acme/alpha read --path skills/read --description "Read v2"` 与 `"$H" push-upstream acme/beta review --path skills/review --description "Review v2"`，并把声明补上不存在的 `ghost`（`acme/ghost`）。运行 `"$H" cli --evidence sync-and-links/sync-partial-failure.json -- sync`，退出码 `1`，TOON 含 `summary: "3 sources (updated 1, failed 2); 1 link (exists 1)"`、表头 `sources[3]{repo,commit,action,old_commit,error}:`，`acme/alpha` 行 `action` 为 `failed` 且 `error` 含 `git pull`、`acme/beta` 行为 `updated`、`acme/ghost` 行为 `failed`；`links[1]` 仅含 `review,exists,`（失败源 `acme/alpha` 不参与本轮链接）；`stale` 仍为符号链接（存在源失败时跳过 prune）；`help` 含 `skill-manager source update --reset acme/alpha` 与 `skill-manager sync`。运行 `"$H" inspect --evidence sync-and-links/after-partial-state.json`，确认 `acme/beta` HEAD 已更新而 `acme/alpha` 记录仍为旧 HEAD。
- **验证 `link --dry-run` / `sync --dry-run` 零写入与预览动作。** 在已有 `acme/alpha` 声明与 `read` 链接的项目中运行 `"$H" cli --evidence sync-and-links/link-dry.json -- link --dry-run` 与 `"$H" cli --evidence sync-and-links/sync-dry.json -- sync --dry-run`，退出码均为 `0`，TOON 含 `dry_run: true` 与 `links[...]` 行 `action` 为 `unchanged`；运行 `"$H" push-upstream acme/alpha audit --description "Audit dependencies"` 后再运行 `sync --dry-run`，TOON 含 `sources[1]{repo,commit,action,old_commit}:` 与行 `acme/alpha,<远端新 commit>,would_update,<本地旧 commit>`；随后执行 `"$H" inspect --evidence sync-and-links/dry-state.json` 与运行 `"$H" cli -- source list` 确认 `config.json` commit 与缓存 HEAD 均未变化、`read` 软链未改动且未创建 `audit` 缓存目录。
- **验证上游改路径提醒与技能级变更摘要。** 在上游 `work/acme/alpha` 删除 `skills/read` 并把同名 `name: read` 的 `SKILL.md` 移到 `skills/read-v2` 后提交推送，运行 `"$H" cli --evidence sync-and-links/sync-relocated.json -- sync`（退出码 `0`），TOON 的 `read` 链接行为 `skipped` 且 `reason` 含 `found at 'skills/read-v2'` 与 `skill-manager enable --replace acme/alpha read`；再运行 `"$H" cli --evidence sync-and-links/doctor-relocated.json -- doctor`，`declared_path_invalid` 行 `message` 含 `found at 'skills/read-v2'` 且 `fix` 为 `skill-manager enable --replace acme/alpha read`；执行该命令后 `list` 显示 `read,linked,acme/alpha,skills/read-v2`。运行 `"$H" cli --evidence sync-and-links/update-changes.json -- source update`（有上游新技能提交时），TOON 含 `updates[...]` 表头 `changes` 列且新增技能行含 `+1: audit`；运行 `"$H" tty-run --evidence sync-and-links/update-changes-tty.txt -- source update` 时 updated 行尾附 `(+1: ...)`。
- **真实 GitHub HTTPS 克隆与同步（需外网，单独实例）。** 导出新 `VERIFY_SM_RUN_ID="live-$(date +%s)"` 并重设 `SANDBOX="/tmp/skill-manager-verify-$VERIFY_SM_RUN_ID"`，运行 `"$H" init --mode github --no-sync` 与 `"$H" doctor`（要求 `"ok": true`）。向 `"$SANDBOX/project/.skill-manager.json"` 写入 `{"skills":[{"name":"verify-skill-manager","repo":"CNife/skill-manager","path":".agents/skills/verify-skill-manager"}]}`，运行 `"$H" cli --evidence sync-and-links/sync-github-live.json -- sync`（退出码 `0`）与 `"$H" inspect --evidence sync-and-links/sync-github-live-state.json`。逐项断言：
  1. 符号链接 `"$SANDBOX/project/.agents/skills/verify-skill-manager"` 解析目标等于缓存技能目录 `"$SANDBOX/cache/skill-manager/repos/CNife/skill-manager/.agents/skills/verify-skill-manager"`；
  2. 经符号链接读取 `SKILL.md` 首行为 `---`；
  3. `config.json` 中 `sources["CNife/skill-manager"].commit` 等于缓存 `HEAD`（`inspect` 的 `cached_repos["CNife/skill-manager"].head`）；
  4. 缓存 `.git` 存在且稀疏工作树包含 `.agents/skills/verify-skill-manager/SKILL.md`，不包含任何 `src/` 下文件；
  5. `sync` 证据 `stdout` 为非 TTY TOON，包含 `scope: project`、`summary:`、表头 `sources[1]{repo,commit,action}:`（含 `CNife/skill-manager` 与 `cloned`）以及表头 `links[1]{name,action,target}:`（含 `verify-skill-manager` 与 `created`）。
  结束后对该实例执行 `"$H" cleanup`。

## Gotchas

- `link` 不执行任何 git 或网络子进程；声明文件不存在是零态 `nothing to link`，但 0 字节声明文件仍按配置错误拒绝。
- 声明数为 `0` 且受管残留链接 `>=5` 时，`link` 与 `sync` 都以 `prune_refused` 拒绝且不删除任何链接；传 `--prune-all` 才执行清理。
- 失败源行带 `error` 与 `recovery` 命令；只要存在失败源或缺失缓存源，`sync`/`link` 会跳过 `prune_managed_links`，避免误删仍被声明的链接。
- `sync` 会清理不再声明的受管链接（`prune_managed_links`），但不会删除指向缓存外部的外部符号链接或本地实体目录；`disable <name>` 或看板取消勾选同样只清理受管链接。
- `links` 行的 `reason` 列只在存在 `skipped` 行时出现；`sync` 汇总仍按 `created`/`exists`/`updated`/`removed`/`skipped` 计数，dry-run 则以 `would_create`/`would_update`/`would_skip`/`would_prune`/`unchanged` 计数。
- `--dry-run` 不写 `config.json`、不创建缓存目录、不改软链；`sync --dry-run` 对未缓存源输出 `would_clone` 并在链接计划中跳过该源，对 `ls-remote` 失败源输出 `failed` 并跳过 prune 预览。
- 上游改路径提醒只提示不改声明；多候选时必须由用户显式传 `path` 形式执行 `enable --replace <repo> <path>`。
- `sync` 会对已声明的已缓存源执行 `git pull --ff-only`；未被引用的缓存源不会被拉取。
- 若将项目配置清空为空文件（0 字节）再运行 `sync` 或 `list`，会按配置错误处理（退出码 `1`，TOON `code: config_error`）；只有文件不存在才视为空声明集。
- `NO_COLOR` 仅去掉颜色转义序列，保留表格边框与列对齐；`tty-run` 正文剥离 ANSI 便于阅读，通过证据头 `has_ansi_color=True|False` 区分彩色与无色输出。
- `list` 的 TOON 默认字段为 `name,link,repo,path`；断言 `enabled_globally` 或 `global_conflict` 时必须通过 `--fields` 显式请求。
- 本配方会通过 `push-upstream` 推进本地上游提交，复跑或切到其他功能前须执行 `"$H" reset --reseed`。
- `sync-github-live` 依赖外网访问 GitHub；`--mode github` 实例不可使用 `push-upstream` 或 `reset --reseed`，验证结束后必须执行 `"$H" cleanup`。
