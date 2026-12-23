# Skill Manager

按项目声明式启用 coding agent 技能：Skill 只在 Source 中保留一份，项目通过符号链接引用，全局技能保持精简。

## Language

**Skill / 技能**:
含 `SKILL.md` 的目录，可被遵守 `./.agents/skills/`（及可选 `~/.agents/skills/`）约定的 coding agent 启用。
_Avoid_: package, installable, 包

**Source / 源仓库**:
以 `owner/repo` 标识的 GitHub 仓库，克隆进缓存后可提供一个或多个 Skill。
_Avoid_: registry, remote, 远端, 注册表

**Skill declaration / 技能声明**:
项目或全局技能声明文件中的一条启用记录，由 `name`、`repo`、`path` 组成。
_Avoid_: skill ref, entry, 安装项

**Project config / 项目配置**:
`./.skill-manager.json`，声明本项目启用哪些 Skill。
_Avoid_: manifest, lockfile, 清单

**Global config / 全局配置**:
XDG 配置文件（默认 `~/.config/skill-manager/config.json`），记录各 Source 及其 HEAD commit。
_Avoid_: ledger, database, 台账

**Global skills declaration / 全局技能声明**:
`~/.skill-manager.json`，声明用户全局启用哪些 Skill；与项目配置同形（`{skills:[...]}`）。与 Global config 区分：本文件只存技能声明。
_Avoid_: global config, user manifest

**Scope / 作用域**:
命令作用的目标范围：`project`（默认，`./`）或 `global`（`--global`，用户 home）。两者共享 Source 与缓存，仅声明文件与 Link 目录不同。
_Avoid_: mode, level

**Source cache / 源缓存**:
XDG 缓存目录（默认 `~/.cache/skill-manager/repos/`），存放已克隆的 Source。缓存是 Source 的**稀疏切片**（git 原生 sparse-checkout + blobless partial clone），工作树只落物化集合，不是整树镜像。
_Avoid_: library, global library, 全局技能库

**Materialization set / 物化集合**:
Source 树中必须落到缓存工作树的目录集合：树里所有含 `SKILL.md` 的目录，**不做隐藏/噪声过滤**（发现侧在 `--all` 下可能看见它们）。嵌套 skill 只留最外层，与扫描器的 skill-root 截断一致。根级 `SKILL.md`（整仓 skill）例外：该 Source 物化整棵树，因为这类 skill 的资产可能在任何子目录。
_Avoid_: sparse set, checkout set, 检出集合

**Link / 链接**:
`./.agents/skills/<name>`（项目）或 `~/.agents/skills/<name>`（全局）下的符号链接，指向源缓存内某个 Skill 目录。
_Avoid_: install, copy, 安装

**sync / 同步**:
幂等操作：确保 Source 已克隆、记录 HEAD、为已声明 Skill 创建或更新 Link，并清理未声明的受管 Link（外部链接与实体目录保持不变）。作用于当前 Scope（项目或全局）。
_Avoid_: restore, apply, 恢复, 应用

**enable / 启用**:
向当前 Scope 的技能声明文件追加一条或多条 Skill declaration 并执行 sync；`enable [--all] <owner/repo> <name>…` 或 `enable [--all] <name>…` 批量非交互执行（整批原子：任一名字无效则整批不生效；带 repo 时可克隆缺失 Source，但绝不 pull）。无参调用直接返回用法错误并指向批量参数或 TTY Skill Board。
_Avoid_: add, install, 添加, 安装

**disable / 禁用**:
从当前 Scope 的技能声明文件移除一条或多条 Skill declaration 并清理对应 Link；`disable <name>…` 批量非交互执行（宽松：未启用的名字为幂等 no-op）。无参调用直接返回用法错误并指向批量参数或 TTY Skill Board。
_Avoid_: remove, uninstall, 删除, 卸载

**Board / 看板**:
裸 `skill-manager`（不带子命令）在 TTY 中打开的唯一交互界面：列出当前 Scope 全部可声明技能，按 Source 分节；每行的勾选状态就是目标声明态（新勾选 = 启用、取消勾选 = 禁用、同名换行 = 换源），直接打字过滤，`↑/↓` 或 `Ctrl-P`/`Ctrl-N` 移动，空格切换，Enter 原子提交，Esc 先清过滤再次取消，`Ctrl-C` 立即取消。非 TTY 下裸命令改为输出 Home View；Board 需要终端与已缓存 Source。
_Avoid_: TUI, manage screen, dashboard, 面板

**Human output / 人类输出**:
stdout 是 TTY 时的输出轨：由 `render` 模块渲染——结构化的走分节圆角表格，状态词带色，长路径按 CJK 宽字符折行，进度/空态/错误走不成表的行流，长任务留一行原地刷新的实时行；`NO_COLOR` 保留表格结构并关闭颜色，面向终端前的人。
_Avoid_: text output, pretty output, 文本轨, 人读输出

**TOON output / TOON 输出**:
非 TTY（管道、重定向、CI）下的 AXI 纯 TOON 输出轨：stdout 上单个 TOON 文档（对象缩进、基本标量转义、均一对象数组表格 `items[N]{k1,k2}:`），无色、无进度行；默认只给最小决策字段（`--fields` 展开），附预计算 `summary`、明确零态与可执行 `help` 建议，长文本默认截断到 500 字符（`--full` 解除）。业务错误同样以 TOON 写到 stdout（含 `error`、`code`、可选 `help`），退出码 `0`（成功与幂等 no-op）、`1`（业务错误）、`2`（用法与参数错误）；进度与诊断仅走 stderr。
_Avoid_: JSON output, machine mode, 机器轨, 结构化输出, JSON envelope

**Home View / 主页视图**:
非 TTY 下裸 `skill-manager`（含 `--global`）输出的 AXI 首页：包含 `bin`、`description`、`scope`、`summary`、`skills` 与 `help`，退出码 `0`；TTY 下同一裸命令进入 Skill Board。
_Avoid_: landing page, dashboard, home screen

## Dual-scope model

Two declaration scopes share one model, one Source cache, and one Global config
(Sources are global by design; only declarations and Links are per-scope):

- **Project scope** (default): `./.skill-manager.json` + `./.agents/skills/`. The
  declaration is **team-shared** — it is committed with the repo and answers
  "which Skills does this project need for everyone working on it?".
- **Global scope** (`--global`, the user's home): `~/.skill-manager.json` +
  `~/.agents/skills/`. The declaration is **personal preference** — it answers
  "which Skills do I want everywhere, independent of any project?".

Same-name overlap across scopes is a **supported scenario** when both scopes
reference the same Source (same repo and path): the project declares a Skill for
its collaborators while the user declares the same Skill globally for
themselves. `list` marks this benign overlap with `⊕`; the Skill Board shows the
same marker and keeps it neutral. Overlap from *different* Sources is a
conflict: `enable` and the Skill Board reject it with a resolution hint in both
directions (project and `--global`).

**Cache invariant**: only `sync` and `source update` may *update* already
cached content. `enable <repo> <name>` and `source add` may clone a missing
Source into the cache and register it in the Global config, but they never pull
— an existing cached clone is left untouched.

**Cache shape**: a cached Source is a *sparse slice* of its repo (blobless
partial clone, full history, worktree limited to the Materialization set).
Materialization is part of cached content, so the `clone_source` /
`pull_source` seam is its only writer — a pre-existing full clone is slimmed in
place by the next `sync` / `source update`, with no migration command. The full
tree comes back with git's own `sparse-checkout disable`.
