# Skill Manager

Project-scoped declarative skill manager for coding agents that load skills from `./.agents/skills/` (and optionally `~/.agents/skills/`). Distributed as a native Blood binary.

**One source, many projects, slim globals.** Each skill lives once in a cached Source. Projects get symlinks (Links), not copies. Keep agent-global skills minimal; declare per project what you actually need.

Compatible with any agent that discovers skill directories containing `SKILL.md` under those paths ([pi](https://github.com/earendil-works/pi-coding-agent) is one example).

Project Links live under `./.agents/skills/`; user-global Links under `~/.agents/skills/` are managed with the same model via `--global` (see [Global skills](#global-skills)).

## Features

- **Declare and sync project skills** — write `.skill-manager.json`, run `skill-manager sync`
- **Inspect source and link status** — `skill-manager list` (`linked` / `external` / `broken` / `unlinked`)
- **Unified Skill Board** — bare `skill-manager` in a TTY opens one screen for enabling, disabling, and same-name source switching; `--global` targets the global scope
- **Batch enable / disable** — non-interactive `enable <repo> <name>...` / `disable <name>...`, atomic enable and lenient disable
- **Skill detail & previews** — `show <name>` panorama across project/global scopes, cache, links, and `SKILL.md`; `link --dry-run` / `sync --dry-run` zero-write previews
- **Parallel sources & change summaries** — multi-source `source update` / `sync` run bounded parallel git work and report added/modified/removed skill names per updated source
- **Upstream path relocation hints** — `doctor`, `link`, and `sync` point moved skills at their new cached path with an executable `enable --replace` command
- **Manage source cache** — `skill-manager source list|add|remove|update|available-skills`
- **Global skills** — `--global` applies to the bare command and to `sync` / `list` / `enable` / `disable` / `doctor` (`~/.skill-manager.json`, `~/.agents/skills/`); `source` subcommands are always shared and accept `--global` as a no-op warning
- **Filtering and JSON-free diagnostics** — `list` and `source available-skills` accept `--filter <substr>`; `doctor` grades findings as `error` / `info` and `--strict` turns any `error` into exit `1`
- **Agent-first output** — non-TTY stdout is pure TOON with precomputed summaries, minimal default fields, and executable help suggestions (see [Output](#output))
- **Human tables on TTY** — sectioned rounded tables, colored status words, CJK-aware wrapping, and `NO_COLOR` support

## Install

Prebuilt binaries are published on [GitHub Releases](https://github.com/CNife/skill-manager/releases) for:

| Platform | Asset |
|----------|-------|
| Linux `x86_64` | `skill-manager-linux-x86_64` |
| Linux `arm64` | `skill-manager-linux-arm64` |
| macOS `arm64` | `skill-manager-darwin-arm64` |

Every release includes `SHA256SUMS.txt`.

### Install script

```bash
curl -fsSL https://raw.githubusercontent.com/CNife/skill-manager/main/scripts/install.sh | bash
```

The script detects the platform, downloads the matching binary and `SHA256SUMS.txt` from the latest release (or `SKILL_MANAGER_VERSION=vX.Y.Z`), verifies the checksum, and installs `skill-manager` into `~/.local/bin` (or `SKILL_MANAGER_INSTALL_DIR`).

### GitHub Releases

```bash
TAG=vX.Y.Z
ASSET=skill-manager-linux-x86_64
BASE="https://github.com/CNife/skill-manager/releases/download/${TAG}"
curl -fLO "${BASE}/${ASSET}"
curl -fLO "${BASE}/SHA256SUMS.txt"
sha256sum --ignore-missing -c SHA256SUMS.txt   # macOS: shasum -a 256 -c SHA256SUMS.txt
install -m 755 "${ASSET}" ~/.local/bin/skill-manager
skill-manager --version
```

### mise (github backend)

```bash
mise use -g github:CNife/skill-manager@latest
```

Pin a release with `github:CNife/skill-manager@vX.Y.Z`.

### From source

Requires `blood` v0.0.30 and `clang`:

```bash
git clone https://github.com/CNife/skill-manager.git
cd skill-manager
blood build --release -o dist/skill-manager
install -m 755 dist/skill-manager ~/.local/bin/skill-manager
```

The version is generated from git tags into `src/version.blood` by `scripts/gen-version.sh`; set `SKILL_MANAGER_VERSION=x.y.z` to override it. `just release` runs generation and the release build.

Runtime requirement: `git` 2.36 or newer (sparse-checkout cone mode).

## Configure

Create `./.skill-manager.json` in your project:

```json
{
  "skills": [
    {"name": "read", "repo": "tw93/Waza", "path": "skills/read"},
    {"name": "kami", "repo": "tw93/Kami", "path": "."}
  ]
}
```

- `name`: symlink name under `./.agents/skills/` (single path component; duplicates error)
- `repo`: GitHub `owner/repo` (both parts must be safe slug components)
- `path`: skill directory inside the repo (`.` for repo-root skills; must contain `SKILL.md`; path traversal is rejected)

## Usage

```bash
skill-manager                          # TTY: Skill Board; non-TTY: Home View
skill-manager --global                 # the same, for the global scope
skill-manager sync                     # clone/update sources, reconcile managed links
skill-manager sync --dry-run           # preview remote HEAD movement and local link plan without writes
skill-manager link --dry-run           # preview link actions without writes
skill-manager show <name>              # declarations, links, cache state, SKILL.md metadata
skill-manager link                     # reconcile managed links offline (zero network)
skill-manager list                     # show sources and skill status
skill-manager list --fields name,link,repo,path,target,enabled_globally,global_conflict
skill-manager list --filter tdd        # case-insensitive substring on name/repo/path
skill-manager enable <repo> <name>...  # batch enable (path derived from cache)
skill-manager enable --all <name>...   # include hidden/internal skills when resolving
skill-manager enable --replace <repo> <name>  # swap a same-name declaration to another source/path
skill-manager disable <name>...        # batch disable
skill-manager disable --keep-link <name>      # remove declaration only, keep on-disk link/dir
skill-manager doctor                   # read-only diagnostic report
skill-manager doctor --strict          # exit 1 when any severity=error problem exists
skill-manager source list              # registered sources and cache status
skill-manager source update --reset <repo>    # discard dirty cache changes and reset to upstream
skill-manager source available-skills --filter tdd
```

## Command reference

### Bare command — Skill Board (TTY) / Home View (non-TTY)

- **TTY** (`stdin` and `stdout` are terminals): opens the interactive Skill Board for the active scope. `--global` opens the global board; `--all` includes hidden and internal skills.
- **Non-TTY** (pipes, redirects, CI): prints the AXI Home View as TOON — `bin`, `description`, `scope`, `summary`, `skills`, optional `warnings`, and `help`. Supports `--fields` and `--full`; `--global` shows the global scope.
- With no cached sources, the TTY board exits `1` with an error naming `source add` / `enable`; the non-TTY Home View still exits `0` with a zero state.

### `sync [--global] [--prune-all] [--dry-run]`

Ensures every Source referenced by the active scope's declaration is cloned or updated, records HEAD in the global config, creates or updates managed Links, and prunes undeclared managed Links. External symlinks and real directories or files are left untouched; `links` rows with `action: skipped` include a `reason` naming the existing entry or external symlink target and the next command to run. Idempotent.

- **Parallel updates**: multiple declared sources are pulled/cloned with bounded concurrency (4 workers) while workers avoid writing `global_cfg`; the main thread aggregates rows in alphabetical `repo` order and writes `config.json` once.
- **Skill change summaries**: an `updated` source carries `changes` computed locally from `git diff --name-status <old>..<new>` aggregated by skill directory (`+N: ...; ~N: ...; -N: ...`, with `+N more` beyond 3 names per group); non-skill file noise reports `no skill changes`. TTY appends the summary to the updated row.
- **Dry-run**: `sync --dry-run` uses read-only `git ls-remote <url> HEAD` to compare each declared source against the local cache HEAD (`would_update`, `would_clone`, `up_to_date`, `failed`), then previews link actions (`would_create`, `would_update`, `would_skip`, `would_prune`, `unchanged`) without cloning, pulling, writing `config.json`, or touching symlinks.
- **Partial failures**: a failing pull/clone records a source row with `action: failed`, `error`, and a `recovery` command, continues with the remaining sources, still reconciles links for successful sources, skips link pruning, prints the failure count with recovery commands, and exits `1`.
- **Empty-declaration guard**: when the declaration list is empty and at least 5 stale managed links would be pruned, `sync` refuses with `prune_refused` (exit `1`) and tells you to pass `--prune-all` to confirm.

### `link [--global] [--prune-all] [--dry-run]`

Pure-offline link reconciliation for the active scope. It shares the same `reconcile_links` core as `sync` (`sync = update declared sources + link`), but never runs `git clone`, `git fetch`, `git pull`, or any network subprocess.

- Missing declaration file is the zero state: `summary: nothing to link`, exit `0`.
- Missing cached sources are reported per repo in `warnings` (`source_not_cached`, per-repo `source add` / scope-aware `sync` hint), cached skills are still linked, link pruning is skipped to avoid deleting links of missing sources, and the command exits `1`.
- Output is the `links` track shared with `sync` (no `sources` block): TOON has `scope`, `summary`, `links`, optional `warnings`, and `help`; TTY streams the same link outcome rows and prints `Nothing to link.` for the zero state.
- The same empty-declaration guard applies; pass `--prune-all` to prune 5 or more managed links with zero declarations.
- `link --dry-run` is strictly offline and zero-write: it previews `would_create`, `would_update`, `would_skip` (with `reason`), `would_prune`, and `unchanged` rows and reports the empty-declaration prune guard as a `prune_refused` warning instead of pruning.
- When a declared skill path disappears from a cached repo, `link` and `sync` emit a `skipped` row whose `reason` names the unique new path and the executable `skill-manager [--global] enable --replace <repo> <name>` command, or lists multiple candidate paths without guessing; zero candidates point at `disable <name>` or `--all`.

### `show <name>`

Panoramic detail for one skill across the current project (when present) and the global scope; `--global` is accepted as a harmless no-op with a short warning. Returns `declared`, per-scope declaration rows (`scope`, `decl_file`, `declared`, `repo`, `path`, `link`, `link_path`, `target` where `target` is the actual `readlink` destination), cached source rows (`repo`, `cached`, `cache_dir`, `commit`, `committed_at`, `dirty`), and the skill block (`dir`, frontmatter `name`/`description`/`internal`, and top-level `files` with directories suffixed `/`). Skills not declared but present on disk or in a cached source are reported with `declared: false`. TTY renders `Scopes`, `Sources`, `Skill`, and `Files` tables.

### `list [--global] [--fields a,b] [--full] [--filter <substr>]`

Lists declared skills with link status (`linked`, `broken`, `external`, `unlinked`) and cached source status, plus a `summary` and cross-scope marks (`⊕` benign overlap, `⚠` conflict). Default fields: `name,link,repo,path`; extra fields: `target,enabled_globally,global_conflict`. `--filter <substr>` keeps rows whose `name`, `repo`, or `path` contains the substring (case-insensitive); a zero-match filter reports `0 skills match filter '<substr>'` instead of an empty declaration state. `--full` disables truncation of warnings; truncated warnings suggest `skill-manager [--global] list --full`.

### `enable [--global] [--all] [--replace] <owner/repo> <name>...` / `enable [--global] [--all] [--replace] <name>...`

Non-interactive batch enable; there is no interactive prompt.

- With `<owner/repo>`, resolves each name in that source, clones a missing source into the cache (registering it in global config) but never pulls an existing cached source.
- Without a repo, resolves names across cached sources only; ambiguous names fail the batch.
- Atomic: every name is validated first; any missing, ambiguous, or cross-scope conflicting name rejects the whole batch with exit `1`. Already-enabled names are idempotent no-ops. The batch syncs once.
- `--replace` accepts a same-name skill already enabled in the same scope from another source or path, atomically rewrites that declaration, and retargets its managed link (`links` outcome `updated`). Cross-scope name conflicts still reject the batch; `--replace` never pulls an already-cached source.
- The `--all` hint appears only when a scan with hidden/internal skills enabled actually finds a matching hidden or internal skill.
- No arguments is a usage error (exit `2`) with a migration hint to batch syntax or the TTY board.

### `disable [--global] [--keep-link] <name>...`

Non-interactive batch disable; there is no interactive prompt. Removes declarations and managed Links. Lenient: names that are not enabled are idempotent no-ops. No arguments is a usage error (exit `2`). `--keep-link` removes only the declaration and leaves every on-disk link or directory untouched (reported as `link_removed: false` with a `kept ... (--keep-link)` note), covering external links that should leave the declaration without touching disk.

### `doctor [--global] [--full] [--strict]`

Read-only diagnostic report over project and global declarations, global config, cache, links, and cross-scope conflicts. Every problem carries a `severity`: `error` or `info`. Undeclared symlinks pointing outside the source cache are `unmanaged_link` (`info`, no action suggested) while undeclared residue links pointing into the cache remain `orphan_link` (`error`, fixed by `skill-manager [--global] sync`); `orphan_source_registered` is also `info` because other projects may still reference the source. The report exits `0` by default; `--strict` exits `1` when any `error`-severity problem is present. `--global` checks only the global declaration, config, and cache — it never reads `./.skill-manager.json` or `./.agents/skills/`. `--full` disables 500-character truncation on problem messages and is suggested by a `help` entry when truncated.

`cache_dirty` suggests `skill-manager source update --reset <repo>` (alongside the cache path to inspect), and `cache_detached_head` suggests the same reset command or a re-clone. `declared_path_invalid` scans the same repo cache: a unique same-name new path adds `found at '<path>'` and fixes with `skill-manager [--global] enable --replace <repo> <name>`; multiple candidates list matching paths and suggest an explicit path replace; zero candidates suggest `disable <name>` or `--all`.

### `source`

```bash
skill-manager source list [--fields repo,commit,url,cached]
skill-manager source add <owner/repo>
skill-manager source remove <owner/repo>
skill-manager source update [--reset] [owner/repo]
skill-manager source available-skills [owner/repo] [--all] [--fields name,repo,path,description] [--full] [--filter <substr>]
```

- Source subcommands always operate on the shared source cache; `--global` is accepted as a no-op and reported in `warnings` (non-TTY) or on stderr (TTY) as `--global is not needed for 'source <subcmd>'; sources are always shared`.
- Invalid `<owner/repo>` values fail with `usage_error` and exit `2` for `source add` / `remove` / `update` / `available-skills` and `enable`.
- `source list` is read-only: registered repos, recorded commits, cache status (`cached` / `missing`), and optional `url`. Default fields: `repo,commit,cached`.
- `source add` clones and registers a source; adding an existing source is an idempotent no-op reporting `already_exists`. Its `--help` documents the `owner/repo` format, sparse cache layout, root `SKILL.md` (`path: .`) rule, and symlink semantics.
- `source remove` deletes the cache and registration; it does not edit declarations, and warns when project or global declarations still reference the source.
- `source update [--reset] [owner/repo]` updates one source or all registered sources and re-derives the sparse slice. Multiple sources run with bounded concurrency (4 workers) and are aggregated in alphabetical `repo` order with one `config.json` write. Updated sources include an optional `changes` summary of added/modified/removed skill directories. A failing pull/clone records `action: failed` with `error` and a `recovery` command, continues with the remaining sources, outputs the failure count with recovery commands, and exits `1`. `--reset` first lists the dirty modifications and untracked files to be discarded (`discarded` rows in TOON, streamed entries in TTY), then runs `git fetch && git reset --hard FETCH_HEAD && git clean -fd`, reattaches a detached HEAD to the remote default branch, and recomputes sparse materialization; `doctor` points `cache_dirty` and `cache_detached_head` fixes at `skill-manager source update --reset <repo>`.
- `source available-skills` scans cached checkouts; default fields `name,repo,path`, optional `description`; `--all` includes hidden and internal skills; `--filter <substr>` matches `name`, `repo`, or `path` case-insensitively. Truncated-description and `--all` help suggestions preserve the original `--all` / `--filter` invocation.

### Version

`-v`, `-V`, and `--version` are a fast path evaluated before any disk or config I/O; they print `skill-manager <version>` and exit `0`.

## Human output (TTY)

On a terminal, `skill-manager list` is a sectioned, column-aligned table:

```
Sources
╭──────────┬──────────┬───────╮
│repo      │ HEAD     │ status│
├──────────┼──────────┼───────┤
│tw93/Waza │ 7f7a1c8e │ cached│
╰──────────┴──────────┴───────╯

Skills
╭─────────┬────────┬────────┬───────────┬────────────────╮
│name     │ status │ global │ repo      │ path           │
├─────────┼────────┼────────┼───────────┼────────────────┤
│read     │ linked │        │ tw93/Waza │ skills/read    │
│research │ linked │        │ tw93/Waza │ skills/research│
╰─────────┴────────┴────────┴───────────┴────────────────╯
```

- `status` is one actionable word per row: `linked` = normal, `unlinked` / `broken` = fixable with `skill-manager sync`, `external` = the link points elsewhere and is left alone.
- `global` carries a cross-scope mark: `⊕` = also enabled globally from the *same* source, `⚠` = enabled globally from a *different* source (a conflict to resolve). The table legend explains whichever mark appears.
- `repo` and `path` sit on the right; a narrow terminal folds a long `path` rather than clipping it. Long paths display relative to the current directory when possible, else `~`-abbreviated, else absolute.
- Status words are colored by meaning (`linked` / `cached` green, `broken` / `⚠` red, `external` / `unlinked` / `missing` yellow); `NO_COLOR` keeps the table structure and drops the color.
- Long operations show one in-place progress line on **stderr** (`[2/7] pulling owner/repo...`), cleared when the operation finishes; each completed operation emits one result line on **stdout** (`✓ repo action commit`, `✓ skill linked target`) as it finishes.
- `doctor` groups problems into one section per code, busiest code first, and states a fix once per section when every problem in it shares one; when fixes differ, each row keeps its own `fix` column. Each row shows its `severity` (`error` / `info`). Errors print `✗  Error: …` on stderr.

## Skill Board

`skill-manager` with no command in a terminal opens the board: the single interactive way to change what a scope declares. It lists every available skill, grouped by source, with what is already declared checked.

```
? Skills (project scope) unsaved +1 −1 (type · ↑↓ · space · enter=apply · Esc/Ctrl-C)
   ── mattpocock/skills (4) ──
 ❯ ● tdd
   ● research
   ● prototype  ·  link broken
   ○ domain-modeling
   ── tw93/Waza (2) ──
   ● ⊕ write
   ○ kami
   ── declared · not in cache (1) ──
   ● legacy  ·  gone/removed
```

Keys:

| Key | Action |
|-----|--------|
| Type letters | Live, case-insensitive filter over rows |
| `↑` / `↓`, `Ctrl-P` / `Ctrl-N` | Move selection across rows (headers skipped) |
| `Space` | Toggle the pointed row; checking a same-name row from another source unchecks the old one |
| `Enter` | Apply all changes atomically and exit |
| `Esc` | Clear a non-empty filter; with an empty filter, cancel and exit `1` without writing |
| `Ctrl-C` | Cancel immediately and exit `1` without writing |
| Backspace | Edit the filter |

- **Checkboxes are the wanted state.** Newly checked rows are enabled, unchecked rows are disabled, and pressing Enter with nothing changed writes nothing. `unsaved +N −M` in the prompt is the change preview.
- **A name appears once.** Checking a same-name row from another source unchecks the old one in the same keystroke: that is how a skill moves between sources.
- **Rows are grouped by source**, with declared skills the cache can no longer serve in a trailing `declared · not in cache` group — unchecking them removes the stale declaration.
- **Two cross-scope marks**: `⊕` = also declared in the *other* scope from the *same* source (benign), `⚠` = declared in the other scope from a *different* source (a conflict); the detail line names the scope and explains the mark. Link state is spelled out (`link broken`, `not linked`, `link outside this manager`) because the board shows it but `sync` is what fixes it.
- **The commit is atomic**: a name checked twice, or a new enable that collides across scopes, rejects the whole batch before anything is written — the message names the `disable` / `--global disable` call that resolves it. Declaration edits land in one file write, then new sources are cloned (never pulled) and links created.
- **Terminal only**: the board needs a TTY and at least one cached source. Non-TTY bare invocation returns the Home View instead; scripts use `enable <repo> <name>...` / `disable <name>...`.
- Hidden and internal skills are not listed by default (same rule as `enable`); a declared one still shows up so it can be turned off, and `--all` widens the listing.
- `--global` opens the same board aimed at the global declaration.

## Output

Output has two tracks, and **stdout alone** decides which one runs — is it a terminal or not? There is no output-format flag.

### TTY: Human track

Rounded, column-aligned tables with colored status words, CJK-aware wrapping, and a legend for cross-scope marks. Progress and diagnostics go to stderr; result lines go to stdout. `NO_COLOR` disables color while keeping structure.

### Non-TTY: AXI pure TOON track

Stdout receives one TOON document (Token-Oriented Object Notation) with no color and no progress lines; progress and diagnostics stay on stderr.

- **Minimal default fields**: `list` / Home View default to `name,link,repo,path`; `source list` to `repo,commit,cached`; `source available-skills` to `name,repo,path`. Use `--fields a,b` to expand (`target`, `enabled_globally`, `global_conflict`, `url`, `description`).
- **New Phase 3 shapes**: `show` emits `name`, `declared`, `summary`, `scopes[]`, `sources[]`, optional `skill`, optional `warnings`, and `help`; `link --dry-run` / `sync --dry-run` add `dry_run: true` and preview action words; `sources[]`/`updates[]` rows add `changes` only when changes are present.
- **Precomputed `summary`**: every list/report includes counts so callers do not recount rows.
- **Content truncation**: long warnings, doctor messages, and skill descriptions truncate at 500 characters with `... (truncated, N chars total)`. Pass `--full` to disable truncation; the emitted `help` suggests the exact `--full` command when truncation occurs.
- **Definitive empty states**: zero declarations, sources, or available skills return an explicit zero state plus next-step `help`, with exit code `0`.
- **Executable `help`**: suggestions carry `--global` automatically and use placeholders (`<owner/repo>`, `<name>`) where values are dynamic.
- **Structured errors**: errors are TOON on stdout with `error`, `code`, and optional `help`; unknown flags and invalid values fail with exit `2` before any external command runs. Exit codes: `0` success or idempotent no-op, `1` business error, `2` usage or argument error.

Home View (`skill-manager` with stdout piped):

```toon
bin: skill-manager
description: Project-scoped declarative skill manager for coding agents
scope: project
summary: "2 skills (linked 2, broken 0, external 0, unlinked 0), 1 of 1 sources cached"
skills[2]{name,link,repo,path}:
  read,linked,tw93/Waza,skills/read
  kami,linked,tw93/Kami,.
help[2]: skill-manager doctor,skill-manager enable <owner/repo> <name>
```

`list` with expanded fields:

```bash
skill-manager list --fields name,link,repo,path,target,enabled_globally,global_conflict
```

```toon
scope: project
summary: "2 skills (linked 2, broken 0, external 0, unlinked 0), 1 of 1 sources cached"
skills[2]{name,link,repo,path,target,enabled_globally,global_conflict}:
  read,linked,tw93/Waza,skills/read,/home/me/.cache/skill-manager/repos/tw93/Waza/skills/read,false,false
  kami,linked,tw93/Kami,.,/home/me/.cache/skill-manager/repos/tw93/Kami,true,false
help[2]: skill-manager doctor,skill-manager enable <owner/repo> <name>
```

Available skills, including `description` with `--full`:

```bash
skill-manager source available-skills tw93/Waza --fields name,repo,path,description
skill-manager source available-skills tw93/Waza --fields name,repo,path,description --full
```

```toon
summary: 1 available skill in tw93/Waza
skills[1]{name,repo,path,description}:
  read,tw93/Waza,skills/read,Read and summarize documents ... (truncated, 812 chars total)
help[3]: "Run `skill-manager source available-skills tw93/Waza --fields name,repo,path,description --full` to see full descriptions",skill-manager enable <owner/repo> <name>,skill-manager source available-skills tw93/Waza --all
```

With `--full`, the `description` is complete and the truncation `help` entry disappears.

Zero state:

```toon
scope: project
summary: "0 skills (linked 0, broken 0, external 0, unlinked 0), 0 of 0 sources cached"
skills: 0 skills declared in .skill-manager.json
help[2]: skill-manager source available-skills,skill-manager enable <owner/repo> <name>
```

Usage error (`skill-manager wat`, exit `2`):

```toon
error: unknown command `wat`
code: usage_error
help[2]: "Valid commands: sync, list, enable, disable, doctor, source",Run `skill-manager --help` for usage and examples
```

Every command and subcommand supports focused `--help` / `-h` (usage, flags with defaults, allowed values, and examples). `-v`, `-V`, and `--version` print the version and exit `0` with no disk or config I/O.

Version fast path (no disk or config I/O):

```bash
$ skill-manager -v
skill-manager 0.14.0
$ skill-manager -V
skill-manager 0.14.0
$ skill-manager --version
skill-manager 0.14.0
```

## Global skills

Add `--global` to a bare `skill-manager` or to `sync` / `link` / `list` / `enable` / `disable` / `doctor` to target user-global skills instead of the project. The user's home is treated as a project: declarations live in `~/.skill-manager.json` and links land in `~/.agents/skills/`. Sources and the cache are shared across scopes; `source` subcommands accept `--global` as a no-op (with a warning) because sources are always shared.

```bash
skill-manager --global sync                  # link globally-declared skills into ~/.agents/skills/
skill-manager --global list                  # show global skills status
skill-manager --global                       # the same board, aimed at the global declaration
skill-manager --global enable <repo> <name>...  # declare globally + sync (batch)
skill-manager --global disable <name>...        # remove global declarations + links (batch)
skill-manager --global list --fields name,link,repo,path,target
skill-manager doctor --global                   # check global scope + config + cache only
```

Running `skill-manager` from `~` without `--global` targets `~/.skill-manager.json` too (home *is* the global project) — intentional, not a collision.

## Project vs. global scope

The two scopes answer different questions. The project declaration
(`./.skill-manager.json`, committed with the repo) is **team-shared**: it says
which skills the project needs for everyone working on it. The global
declaration (`~/.skill-manager.json`) is **personal preference**: it says which
skills you want everywhere, independent of any project.

Declaring the same skill in both scopes is a supported scenario when both come
from the same source — the project enables it for collaborators, you enable it
globally for yourself. `list` and the Skill Board mark such benign overlap with
`⊕`; enabling the same name from *different* sources across scopes is a hard
error with a resolution hint. The source cache is shared: a source is cloned
once and both scopes link against it.

Only `sync` and `source update` ever update already-cached sources; `link` is pure offline and never runs git or network commands. `enable`
and `source add` may clone a missing source (registering it in the global
config) but never pull — a cached clone is used as-is, however stale.

## Source repository management

```bash
skill-manager source list                    # list registered sources and HEAD status
skill-manager source add <owner/repo>        # add and clone a new source
skill-manager source remove <repo>           # remove source (cache + config)
skill-manager source update [repo]           # update one or all sources
skill-manager source available-skills [repo] # list skills in the cache (no project config)
skill-manager source available-skills --all  # include hidden/internal skills
skill-manager source available-skills --filter tdd  # case-insensitive name/repo/path match
```

`sync` is idempotent: it creates, updates, and prunes symlinks pointing inside the source cache to match declarations, while leaving external symlinks and non-symlink entries untouched (skipping collisions with a `reason` naming the existing entry or external target). Sources are derived from the declared skills' `repo` fields.

`link` runs the same reconcile step without network access: use `skill-manager source update && skill-manager --global link` to refresh shared sources once and then relink offline (no duplicated pull).

**Cache shape.** A Source cache is a *sparse slice*, not a full mirror: it is cloned with `git clone --filter=blob:none --sparse` (history kept in full) and its working tree materializes only the directories that contain a `SKILL.md` — plus root-level files. The set is unfiltered, so hidden and noise directories (`node_modules/…`, `.archive/…`) land too; anything `--all` can discover is therefore on disk. A repo whose *root* holds `SKILL.md` is materialized whole, since such a skill's assets may live anywhere.

`sync` / `source update` re-derive the slice on every pull, so upstream skill directories appear after one update, and a pre-existing full clone is slimmed in place — no migration step. Need the full tree back? Run git's own command:

```bash
git -C ~/.cache/skill-manager/repos/<owner>/<repo> sparse-checkout disable
```

Slicing touches the working tree only; objects outside it are fetched lazily from origin when needed, so history commands (`git log -p`, `git diff`) need the network and fail slowly when the remote is unreachable, while `rev-parse` / `status` / `ls-tree` (what `doctor`, `sync` and discovery use) stay offline-safe. Shrinking `.git` after heavy lazy fetching means removing the source and adding it again. Requires git 2.36+: the slice is applied with `git sparse-checkout set --cone --skip-checks` (cone mode landed in 2.35, the flag that declares these names directories in 2.36), and cone mode is what keeps root files and takes skill directory names literally instead of as patterns. Older git fails loudly rather than materializing the wrong paths; blobless partial clones date back to 2.19. A server that rejects `--filter` degrades to a normal clone: less saving, no failure.

### Cold start (new source, no hand-edited JSON)

```bash
skill-manager source add <owner/repo>              # clone + register globally
skill-manager source available-skills <owner/repo> # optional: discover skill names
skill-manager enable <owner/repo> <name>           # declare in project + sync
```

Non-interactive `enable <owner/repo> <name>` clones a source that is not yet cached and registers it in the global config — the same registration `sync` performs — then declares the skill and syncs the batch. It never pulls: a source that is already cached is used as-is, however stale. The repo-less form `enable <name>` resolves names across cached sources only and never clones; for that form, introduce sources with `source add` (or declare in `.skill-manager.json` and `sync`).

### Source skill discovery

`source available-skills` and `enable` share one scanner over the cached Source checkout:

- **Default**: skip noise directories (`node_modules`, `dist`, `build`, `__pycache__`), directories whose names start with `.` (e.g. `.git`, `.archive`, `.curated`), and skills whose frontmatter has `metadata.internal: true`.
- **`--all`**: include those hidden/internal skills. Skill-root truncation still applies: a directory that contains `SKILL.md` is one skill and is not walked further.
- Declared skill `path` values (including under `.archive/`) are unaffected — `sync` / `list` still honor project config as written.

Layouts like `skills/.curated/...` therefore need `--all` to appear in discovery (stricter default than some installers that whitelist curated paths).

The cache materializes every directory holding a `SKILL.md`, so this scanner sees exactly the skills a full clone would.

## Paths (XDG)

| What | Path |
|------|------|
| Global config | `$XDG_CONFIG_HOME/skill-manager/config.json` (default `~/.config/skill-manager/config.json`) |
| Source cache | `$XDG_CACHE_HOME/skill-manager/repos/` (default `~/.cache/skill-manager/repos/`) |
| Project skills declaration | `./.skill-manager.json` |
| Project skills | `./.agents/skills/` |
| Global skills declaration | `~/.skill-manager.json` |
| Global skills | `~/.agents/skills/` |

A Source cache is a sparse slice of its repo — an ordinary git worktree you can run git in, but with only the skill directories materialized (see [Source repository management](#source-repository-management)).

## Development

```bash
just check     # blood check --all-errors, blood lint, blood test
just build     # generate version and build dist/skill-manager
just release   # generate version and build release binary
```

Blood integration tests live in `src/*_tests.blood`; the black-box verification harness lives in `.agents/skills/verify-skill-manager/`.

## Roadmap

The **What** — actionable tickets — lives in the [issue tracker](https://github.com/CNife/skill-manager/issues). This section is the **Why**: the shape skill-manager is growing toward.

### Dual-user design

skill-manager has two users, and every surface must serve both:

- **Humans** — the interactive Skill Board, human tables, and a project config (`.skill-manager.json`) simple enough to read and edit by hand.
- **Agents** — prompt-free batch commands and pure TOON output with summaries, zero states, and executable help.

### Any source

A Source shouldn't be locked to `owner/repo` on GitHub. Arbitrary Git URLs and local directories should qualify too. Pinning a Source to a specific commit or tag for reproducibility is a lower-priority future direction.

### One model, project and global

Project Links and user-global Links (`~/.agents/skills/`) share one declaration-and-sync model via the `--global` flag: keep globals slim, declare per project what you actually need.
