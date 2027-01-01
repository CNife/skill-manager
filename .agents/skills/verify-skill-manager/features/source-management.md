# Source management

源仓库管理让用户把远端 Git 仓库注册并稀疏克隆到共享缓存、按默认或 `--all` / `--filter` 规则发现可用技能、拉取上游新增提交并更新切片（单源失败隔离继续），通过显式 `--reset` 丢弃脏缓存并恢复上游，以及移除不再需要的源仓库；`source` 子命令接受 `--global` 作为 no-op 并给出提示。

## Sub-features

- `source-add-sparse` 克隆含多技能的仓库并仅物化技能目录与根文件，排除非技能目录。
- `source-add-root-full` 克隆根目录含 `SKILL.md` 的仓库并物化整棵树（含技能资产目录）。
- `source-list` 在非 TTY TOON 轨列出已注册源的 `repo`、40 位 `commit` 与 `cached`（默认不含 `url`，可用 `--fields` 选择），在 Human TTY 轨渲染 8 位 `HEAD`、`cached`/`missing` 状态与 `url` 表格。
- `source-available-filter` 默认跳过点目录和 `metadata.internal: true` 技能，`--all` 放宽发现，`--filter <substr>` 大小写不敏感匹配 `name`/`repo`/`path`。
- `source-global-noop` `source list|add|remove|update|available-skills` 接受 `--global` 作为无害 no-op，并在非 TTY `warnings` 与 TTY stderr 输出提示。
- `source-invalid-repo-usage` 非法 `<owner/repo>` 参数以 `usage_error` 退出码 `2` 拒绝，不再归为 `config_error`。
- `source-update-upstream` 从上游拉取新提交，更新 `config.json` HEAD 并将新技能目录加入稀疏切片。
- `source-update-parallel-changes` 待更新源 `> 1` 时以有界并发（4）执行各 repo 的 pull/clone 与稀疏物化，全部完成后主线程按 repo 字母序汇总并只写一次 `config.json`；`action: updated` 行附带本地 `git diff` 聚合的 `changes` 摘要（`+N`/`~N`/`-N`）。
- `source-update-partial-failure` `source update` 对单个 pull/clone 失败记录 `action: failed`、`error` 与 `recovery` 命令，继续处理其余源，输出失败数与恢复命令并退出码 `1`。
- `source-update-reset` `source update --reset [repo]` 先列出待丢弃的脏改动/未跟踪文件（`discarded` 行），再执行 `git fetch && git reset --hard FETCH_HEAD && git clean -fd`、重新挂回分离 HEAD 并重算稀疏物化。
- `source-remove` 删除缓存与全局配置记录，在仍被声明引用时输出告警。
- `source-github-live` 在 `--mode github` 下通过真实 HTTPS 匿名克隆 `CNife/skill-manager`，并核验稀疏工作树包含 `.agents/skills/verify-skill-manager/SKILL.md` 且排除 `src/`。

## How to get to it (user POV)

- 在终端运行 `skill-manager source add <owner/repo>`。
- 在终端运行 `skill-manager source list`。
- 在终端运行 `skill-manager source available-skills [owner/repo] [--all] [--filter <substr>]`。
- 在终端运行 `skill-manager source update [owner/repo]`。
- 在终端运行 `skill-manager source update --reset [owner/repo]` 修复脏缓存或分离 HEAD。
- 在终端运行 `skill-manager source remove <owner/repo>`。

## Driving it with control-skill-manager

Preconditions:

- 已运行 `"$H" init`（默认 `--mode offline`）且 `"$H" doctor` 返回 `"ok": true`。
- 沙箱缓存与配置为空（若此前跑过其他功能，先运行 `"$H" reset --reseed`）。

- **添加多技能源并验证幂等。** 运行 `"$H" cli --evidence source-management/add-alpha.json -- source add acme/alpha`。退出码 `0`，TOON 含 `action: added`、`repo: acme/alpha`、`commit: <40 位十六进制>` 与 `summary: added acme/alpha at <8 位>`。再次运行 `"$H" cli --evidence source-management/add-alpha-again.json -- source add acme/alpha`，退出码 `0`，含 `action: already_exists` 与 `summary: "already_exists: acme/alpha at <8 位>"`。
- **添加整仓根技能源。** 运行 `"$H" cli --evidence source-management/add-root.json -- source add acme/root-only`。退出码 `0`，TOON 含 `action: added`、`repo: acme/root-only` 与 40 位 `commit:`。
- **核验稀疏切片与整仓物化。** 运行 `"$H" inspect --evidence source-management/after-add-state.json`。在 `cached_repos["acme/alpha"].worktree_files` 中存在 `README.md`、`skills/read/SKILL.md`、`.hidden/secret/SKILL.md`、`skills/internal-tool/SKILL.md`，不存在 `docs/notes.txt`；在 `cached_repos["acme/root-only"].worktree_files` 中同时存在 `SKILL.md` 与 `assets/guide.txt`。
- **对比默认与 `--all` 技能发现。** 运行 `"$H" cli --evidence source-management/available-default.json -- source available-skills acme/alpha`，TOON 含 `summary: 3 available skills in acme/alpha`、表头 `skills[3]{name,repo,path}:` 与行 `read,acme/alpha,skills/read`、`shared,acme/alpha,skills/shared`、`write,acme/alpha,skills/write`，不含 `secret` 与 `internal-tool`。再运行 `"$H" cli --evidence source-management/available-all.json -- source available-skills acme/alpha --all`，TOON 含 `summary: 5 available skills in acme/alpha`，并额外出现行 `secret,acme/alpha,.hidden/secret` 与 `internal-tool,acme/alpha,skills/internal-tool`。
- **核验 `source list` 的 TOON 与 Human 双轨输出。** 运行 `"$H" cli --evidence source-management/source-list-toon.json -- source list`，退出码 `0`，TOON 含 `summary: "2 sources (2 cached, 0 not cached)"`、表头 `sources[2]{repo,commit,cached}:` 以及行 `acme/alpha,<40 位 commit>,true` 与 `acme/root-only,<40 位 commit>,true`（默认输出不含 `url`）。再运行 `"$H" cli --evidence source-management/source-list-url.json -- source list --fields repo,url`，表头为 `sources[2]{repo,url}:` 且含行 `acme/alpha,"https://github.com/acme/alpha.git"`。最后运行 `"$H" tty-run --evidence source-management/source-list-tty.txt -- source list`，退出码 `0`，输出含 `registered sources` 标题、`repo`/`HEAD`/`status`/`url` 表头、8 位 `HEAD` 与两行 `cached` 状态。
- **推送上游新提交并更新源。** 运行 `"$H" push-upstream acme/alpha audit --description "Audit dependencies"` 获取新提交哈希，再运行 `"$H" cli --evidence source-management/update-alpha.json -- source update acme/alpha`。退出码 `0`，TOON 含 `summary: 1 source (updated 1)`、表头 `updates[1]{repo,commit,action,old_commit,changes}:` 与行 `acme/alpha,<新 40 位 commit>,updated,<旧 40 位 commit>,"+1: audit"`，新 `commit` 与 `push-upstream` 返回的哈希一致。随后运行 `"$H" cli --evidence source-management/available-after-update.json -- source available-skills acme/alpha` 确认出现行 `audit,acme/alpha,skills/audit`，运行 `"$H" inspect --evidence source-management/after-update-state.json` 核对 `global_config.sources["acme/alpha"].commit` 等于 `cached_repos["acme/alpha"].head` 且 `worktree_files` 新增 `skills/audit/SKILL.md`（仍不含 `docs/notes.txt`），再运行 `"$H" tty-run --evidence source-management/update-alpha-noop-tty.txt -- source update acme/alpha` 核验 Human 轨流式结果行含 `✓  acme/alpha  up-to-date`。
- **移除未引用与仍被引用的源并验证清理与告警。** 运行 `"$H" cli --evidence source-management/remove-root.json -- source remove acme/root-only`。退出码 `0`，TOON 含 `action: removed`、`repo: acme/root-only`、`summary: removed acme/root-only`，且无 `referenced_scopes`。运行 `"$H" inspect --evidence source-management/after-remove-state.json`，`global_config.sources` 与 `cached_repos` 均不再包含 `acme/root-only`。再运行 `"$H" cli -- enable acme/alpha read` 与 `"$H" tty-run --evidence source-management/remove-alpha-referenced-tty.txt -- source remove acme/alpha`，退出码 `0`，输出同时包含 `Warning: source 'acme/alpha' is still referenced by project declarations` 与 `✓  acme/alpha  removed`；运行 `"$H" inspect --evidence source-management/after-remove-alpha-state.json` 确认 `acme/alpha` 缓存与注册记录已删而项目声明仍保留 `read`。
- **验证多源并行更新按 repo 字母序汇总并各自持久化 HEAD。** 运行 `"$H" reset --reseed` 后 `source add acme/alpha`、`source add acme/beta` 与 `source add acme/root-only`；对多个上游推送新提交后运行 `"$H" cli --evidence source-management/update-parallel.json -- source update`，退出码 `0`，TOON `updates[3]` 行按 `acme/alpha`、`acme/beta`、`acme/root-only` 字母序输出，且 `"$H" cli -- source list` 与 `"$H" inspect` 显示 `config.json` 三个 commit 均等于各自缓存 `HEAD`。
- **验证部分失败隔离与 `--reset` 丢弃脏缓存。** 运行 `"$H" reset --reseed` 后运行 `"$H" cli -- source add acme/alpha` 与 `"$H" cli -- source add acme/beta`。向 `"$SANDBOX/cache/skill-manager/repos/acme/alpha/skills/read/SKILL.md"` 写入脏改动，创建未跟踪文件 `"$SANDBOX/cache/skill-manager/repos/acme/alpha/untracked.txt"`；运行 `"$H" push-upstream acme/alpha read --path skills/read --description "Read v2"` 与 `"$H" push-upstream acme/beta review --path skills/review --description "Review v2"`。运行 `"$H" cli --evidence source-management/update-partial.json -- source update`，退出码 `1`，TOON 含 `summary: "2 sources (updated 1, failed 1)"`、表头 `updates[2]{repo,commit,action,old_commit,error}:`，`acme/alpha` 行为 `failed` 且 `error` 含 `git pull`，`acme/beta` 行为 `updated`，`help` 含 `skill-manager source update --reset acme/alpha`。再运行 `"$H" cli --evidence source-management/update-reset-alpha.json -- source update --reset acme/alpha`，退出码 `0`，TOON 含 `summary: 1 source (reset 1)`、表头 `updates[1]{repo,commit,action,old_commit}:` 行 `acme/alpha,<新 40 位 commit>,reset,<旧 40 位 commit>`、表头 `discarded[2]{repo,status,path}:` 行 `acme/alpha,M,skills/read/SKILL.md` 与 `acme/alpha,??,untracked.txt`；运行 `"$H" inspect --evidence source-management/after-reset-state.json` 确认 `global_config.sources["acme/alpha"].commit` 等于 `cached_repos["acme/alpha"].head`、缓存 `SKILL.md` 为 `Read v2` 且 `untracked.txt` 已不存在。运行 `git -C "$SANDBOX/cache/skill-manager/repos/acme/alpha" checkout --detach` 后执行 `"$H" cli -- doctor --full`，`cache_detached_head` 的 `fix` 含 `skill-manager source update --reset acme/alpha`；再运行 `"$H" cli -- source update --reset acme/alpha` 后 `git rev-parse --abbrev-ref HEAD` 返回 `main`。
- **真实 GitHub 远端路径（需外网，单独实例）。** 导出新 `VERIFY_SM_RUN_ID="live-$(date +%s)"` 并重设 `SANDBOX="/tmp/skill-manager-verify-$VERIFY_SM_RUN_ID"`，运行 `"$H" init --mode github --no-sync`、`"$H" doctor`、`"$H" cli --evidence source-management/github-add.json -- source add CNife/skill-manager` 与 `"$H" inspect --evidence source-management/github-state.json`。退出码 `0`，TOON 含 `action: added` 与 `repo: CNife/skill-manager`；`inspect` 中 `cached_repos["CNife/skill-manager"].has_git` 为 `true`，`worktree_files` 含 `.agents/skills/verify-skill-manager/SKILL.md` 且不含 `src/` 下文件；结束后对该实例执行 `"$H" cleanup`。

## Gotchas

- 运行 `"$H" cli -- source list --global` 退出码 `0`，TOON 含 `warnings[1]{code,message}:` 与 `global_noop` 文案 `--global is not needed for 'source list'; sources are always shared`；TTY 轨在 stderr 输出同等提示。
- `source add not-a-repo` 与 `source available-skills not-a-repo` 退出码 `2`，TOON `code: usage_error`。

- `offline` 模式的 `acme/*` 通过沙箱 `$HOME/.gitconfig` 的 `insteadOf` 指向本地 `file://` bare 仓库，跳过 DNS/TLS 与 GitHub HTTPS 协商；只跑完 offline 路径不能把 `source-github-live` 标为已验证。
- `source-github-live` 依赖外网访问 GitHub；`--mode github` 实例不可使用 `push-upstream` 或 `reset --reseed`，验证结束后必须执行 `"$H" cleanup`。
- 稀疏切片在磁盘上故意保留 `.hidden/secret` 与 `skills/internal-tool`（物化集合不做隐藏/内部过滤），过滤只发生在 `available-skills` 与 `enable` 的扫描层。
- `source list` 的 TOON 默认字段为 `repo,commit,cached`，不含 `url`；`url` 值因含 `:` 在 TOON 中带双引号，可通过 `--fields repo,url` 或 `--fields repo,commit,url` 显式选择。
- 若使用 `push-upstream` 修改了本地上游仓库，下一条依赖初始 commit 的验证前必须运行 `"$H" reset --reseed`。
- `source update` 部分失败时仍保存成功源的配置推进，失败源行保留空 `commit`、`error` 与 `recovery`；`--reset` 的 `discarded` 仅列出脏改动与未跟踪文件，忽略被忽略文件。
- 多源更新按 repo 字母序汇总输出并只写一次 `config.json`；`changes` 仅在 `updated` 行存在时出现，非技能文件噪音汇总为 `no skill changes`，单类技能名超过 3 个时截断为 `+N more`。
- `source update --reset` 是唯一丢弃本地缓存改动的入口；普通 `source update` 遇脏缓存只报 `failed`，不会静默重置。
- 对仍被项目或全局声明引用的源运行 `source remove` 在 Human TTY 轨会在 stderr 打印 `Warning: source '<repo>' is still referenced by <scope> declarations`，但不会自动删除声明文件；此时 `list` 与 `doctor` 会暴露缺失缓存与未注册源。
- `source available-skills --filter read` 只返回 name/repo/path 命中 `read` 的行；截断描述 help 与 `--all` 建议会保留原始 `--all` / `--filter` 参数。
