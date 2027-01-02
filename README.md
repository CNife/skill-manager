# Skill Manager

`skill-manager` is a declarative skill manager for coding agents that load `SKILL.md` directories from `./.agents/skills/` and `~/.agents/skills/`. It caches each source repository once and symlinks only the skills each project declares, keeping global skills minimal and project setups reproducible.

Compatible with any coding agent that discovers `SKILL.md` skill directories under `.agents/skills/` (for example, [pi](https://github.com/earendil-works/pi-coding-agent)).

## Installation

**Runtime requirement:** `git` 2.36 or newer (used for sparse-checkout cone mode).

Prebuilt binaries are published on [GitHub Releases](https://github.com/CNife/skill-manager/releases) with `SHA256SUMS.txt` for Linux (`x86_64`, `arm64`) and macOS (`arm64`).

### Install script

```bash
curl -fsSL https://raw.githubusercontent.com/CNife/skill-manager/main/scripts/install.sh | bash
```

Installs the latest release into `~/.local/bin` after verifying its SHA-256 checksum. Override the version or destination with `SKILL_MANAGER_VERSION=v0.14.0` and `SKILL_MANAGER_INSTALL_DIR`.

### mise

```bash
mise use -g github:CNife/skill-manager@latest
# Or pin a specific release:
mise use -g github:CNife/skill-manager@v0.14.0
```

### Manual download

```bash
TAG=v0.14.0
ASSET=skill-manager-linux-x86_64   # or skill-manager-linux-arm64 / skill-manager-darwin-arm64
BASE="https://github.com/CNife/skill-manager/releases/download/${TAG}"
curl -fLO "${BASE}/${ASSET}"
curl -fLO "${BASE}/SHA256SUMS.txt"
sha256sum --ignore-missing -c SHA256SUMS.txt   # macOS: grep " ${ASSET}$" SHA256SUMS.txt | shasum -a 256 -c -
install -m 755 "${ASSET}" ~/.local/bin/skill-manager
skill-manager --version
# skill-manager 0.14.0
```

### From source

Requires `blood` v0.0.30 and `clang`:

```bash
git clone https://github.com/CNife/skill-manager.git
cd skill-manager
blood pkg fetch
SKILL_MANAGER_VERSION=0.14.0 bash scripts/gen-version.sh
blood build --release -o dist/skill-manager
install -m 755 dist/skill-manager ~/.local/bin/skill-manager
```

## Quick Start

### Start from a skill repository

```bash
# 1. Clone and register a shared source repository
skill-manager source add tw93/Waza

# 2. See what skills are available in the cache
skill-manager source available-skills tw93/Waza

# 3. Enable skills for the current project (writes .skill-manager.json and creates symlinks)
skill-manager enable tw93/Waza read

# Or open the interactive Skill Board in a terminal
skill-manager
```

### Sync an existing project

If a repository already commits `./.skill-manager.json`:

```bash
skill-manager sync   # clone/update declared sources and create symlinks
skill-manager list   # verify link status
```

## Core Concepts

### Sources

A **source** is a GitHub repository (`owner/repo`) cloned once into the shared local cache and registered in global config. Sources are always shared across all projects and the global scope.

To stay fast and lightweight, cached sources use blobless sparse checkouts (`git clone --filter=blob:none --sparse`): only directories containing a `SKILL.md` plus root-level files are materialized on disk (if `SKILL.md` lives at the repo root, the whole repo is materialized).

### Project vs. Global scope

- **Project scope (default):** declared in `./.skill-manager.json` (committed with the repo for teammates) and symlinked into `./.agents/skills/`.
- **Global scope (`--global`):** declared in `~/.skill-manager.json` (personal skills available everywhere) and symlinked into `~/.agents/skills/`.

Declaring the same skill in both scopes from the **same** source is supported and marked with `⊕`. Declaring the same skill name from **different** sources across scopes is a conflict (`⚠`): `enable` rejects it and `doctor` flags it.

### Declarations and symlink semantics

- `sync` and `link` are idempotent: they create, update, and prune **managed** symlinks (symlinks pointing into the source cache) so disk state matches the declaration file.
- Existing real directories, regular files, and external symlinks pointing outside the source cache are never overwritten or deleted.
- **Network behavior:** only `sync` and `source update` pull remote updates. `enable` and `source add` clone a missing source but never pull an already-cached one. `link` is strictly offline.

### Skill discovery

`source available-skills`, `enable`, and the Skill Board scan cached sources for directories containing a `SKILL.md` with `name` and `description` frontmatter. By default, hidden dot-directories (such as `.archive` or `.curated`), build/dependency folders (`node_modules`, `dist`, `build`, `__pycache__`), and skills with `metadata.internal: true` are excluded; pass `--all` to include them. Paths declared explicitly in `.skill-manager.json` are always honored.

## Commands

Add `--global` before or after any scoped command (`sync`, `link`, `list`, `enable`, `disable`, `doctor`, or bare `skill-manager`) to target user-global skills instead of the current project.

| Command | Description | Key options |
|---------|-------------|-------------|
| `skill-manager` | Open the interactive Skill Board (TTY) | `--global`, `--all` |
| `skill-manager sync` | Update declared sources and reconcile links | `--global`, `--dry-run`, `--prune-all` |
| `skill-manager link` | Reconcile managed links offline (no network) | `--global`, `--dry-run`, `--prune-all` |
| `skill-manager list` | Show declared skills, link status, and sources | `--global`, `--filter <substr>`, `--fields a,b`, `--full` |
| `skill-manager show <name>` | Inspect declarations, links, cache, and `SKILL.md` across both scopes | — |
| `skill-manager enable [<repo>] <name>...` | Atomically declare and link one or more skills | `--global`, `--all`, `--replace` |
| `skill-manager disable <name>...` | Remove declarations and prune managed links | `--global`, `--keep-link` |
| `skill-manager doctor` | Run read-only diagnostics on config, cache, and links | `--global`, `--strict`, `--full` |
| `skill-manager source list` | List registered sources and cache status | `--fields a,b` |
| `skill-manager source add <owner/repo>` | Clone and register a shared source | — |
| `skill-manager source remove <owner/repo>` | Delete a source's cache and registration | — |
| `skill-manager source update [owner/repo]` | Update one or all registered sources | `--reset` |
| `skill-manager source available-skills [repo]` | List skills available in cached sources | `--all`, `--filter <substr>`, `--fields a,b`, `--full` |

Run `skill-manager <command> --help` for full usage, defaults, and examples, or `skill-manager --version` (`-v`, `-V`) to print the installed version.

### Common workflows

```bash
# Preview remote updates and link changes without writing anything
skill-manager sync --dry-run
skill-manager link --dry-run

# Refresh all shared sources once, then relink global skills offline
skill-manager source update && skill-manager --global link

# Switch an already-enabled skill to another source or updated path
skill-manager enable --replace owner/other-repo skill-name

# Drop a declaration without removing the existing link or directory on disk
skill-manager disable --keep-link skill-name

# Filter declared or available skills (case-insensitive on name, repo, or path)
skill-manager list --filter tdd
skill-manager source available-skills --filter tdd
```

### Interactive Skill Board

Running `skill-manager` (or `skill-manager --global`) in a terminal opens the Skill Board, listing cached skills grouped by source with currently declared skills checked.

| Key | Action |
|-----|--------|
| Type text | Live case-insensitive filter |
| `↑` / `↓` or `Ctrl-P` / `Ctrl-N` | Move selection |
| `Space` | Toggle skill (checking a same-name skill in another source switches to it) |
| `Enter` | Apply all changes atomically and exit |
| `Esc` | Clear active filter, or cancel without writing |
| `Ctrl-C` | Cancel immediately without writing |
| `Backspace` | Edit filter |

The header displays pending changes (`unsaved +N −M`). Stale declarations missing from the cache appear in a trailing `declared · not in cache` group so you can uncheck and remove them.

### Output and exit codes

- **Terminal (TTY):** aligned tables with status colors (`linked`/`cached` green, `broken`/`⚠` red, `unlinked`/`external`/`missing` yellow). Set `NO_COLOR=1` to disable color.
- **Non-TTY (pipes, scripts, CI):** automatically switches to plain, structured output on stdout with progress and diagnostics on stderr.
- **Exit codes:** `0` success or no-op, `1` runtime/business error (or `doctor --strict` with errors), `2` invalid arguments or usage error.

## Configuration & Paths

### Declaration file

Both `./.skill-manager.json` (project) and `~/.skill-manager.json` (global) share the same format:

```json
{
  "skills": [
    { "name": "read", "repo": "tw93/Waza", "path": "skills/read" },
    { "name": "kami", "repo": "tw93/Kami", "path": "." }
  ]
}
```

- `name`: symlink name created under `.agents/skills/` (single path segment, unique per file).
- `repo`: GitHub `owner/repo`.
- `path`: relative directory inside the repository containing `SKILL.md` (use `.` for a repo-root skill).

### Paths

| Purpose | Path |
|---------|------|
| Project declarations | `./.skill-manager.json` |
| Project skill links | `./.agents/skills/` |
| Global declarations | `~/.skill-manager.json` |
| Global skill links | `~/.agents/skills/` |
| Shared source registry | `$XDG_CONFIG_HOME/skill-manager/config.json` (default `~/.config/skill-manager/config.json`) |
| Shared source cache | `$XDG_CACHE_HOME/skill-manager/repos/` (default `~/.cache/skill-manager/repos/`) |

If you need the full working tree of a cached source instead of a sparse checkout:

```bash
git -C ~/.cache/skill-manager/repos/<owner>/<repo> sparse-checkout disable
```

## Troubleshooting & Doctor

Run `skill-manager doctor` for a read-only check across declarations, global config, cached repos, symlinks, and cross-scope conflicts. Findings are graded `error` or `info` with suggested fix commands:

```bash
skill-manager doctor            # inspect current project + global scope
skill-manager doctor --global   # inspect global scope, config, and cache only
skill-manager doctor --strict   # exit 1 if any error-severity issue is found
```

| Symptom | Cause | Fix |
|---------|-------|-----|
| Skill shown as `unlinked` or `broken` | Symlink missing or target moved | Run `skill-manager sync` (or `skill-manager link` if already cached) |
| Skill moved to a new path upstream | Declared `path` no longer has `SKILL.md` | Follow the suggested `skill-manager enable --replace <owner/repo> <name>` (or `disable <name>` if removed) |
| Cache dirty or detached HEAD | Local edits or broken checkout in source cache | Run `skill-manager source update --reset <owner/repo>` to discard local changes and reset to upstream |
| Cross-scope conflict (`⚠`) | Same skill name enabled in project and global from different sources | Disable one side (`disable <name>` / `--global disable <name>`) or switch one with `enable --replace` |
| Empty declaration refuses to prune | Guard triggers when clearing 5+ managed links at once | Re-run with `--prune-all` to confirm removal |
| Link skipped due to collision | Existing real directory or external symlink at `.agents/skills/<name>` | Move/remove the existing entry, or run `disable --keep-link <name>` to drop the declaration only |

## Development

`skill-manager` is written in [Blood](https://github.com/anomalyco/blood) (`v0.0.30`) and uses `clang` and [`just`](https://github.com/casey/just).

```bash
blood pkg fetch   # fetch Blood package dependencies
just build        # build debug binary at dist/skill-manager
just release      # build release binary at dist/skill-manager
just test         # run integration tests
just check        # run compiler checks, lint, tests, and repo checks
```

Use `just version` to regenerate `src/version.blood` from git tags (or set `SKILL_MANAGER_VERSION=0.14.0`).
