import ael
import ael.impl as impl
import ael.ref as ref

# ── Components ────────────────────────────────────────────────────────────────

main = ael.Component("main") {
    title = "Entrypoint & Command Dispatcher"
    statement = "Blood main entry: version fast path, TTY/TOON track selection, scope resolution, command dispatch (sync, link, list, show, enable, disable, doctor, source), dry-run wiring for sync/link, Skill Board launch, source/show --global no-op warning emission, doctor --strict exit gating, failed-source and missing-cache exit 1 gating, and structured error emission with a provided bounded task pool."
    uses = [
        ael.Use(ref.component("cli_parse")) { purpose = "Parse argv, help requests, and the version fast path" }
        ael.Use(ref.component("commands")) { purpose = "Run sync, list, enable, disable, doctor, source, and Home View use cases" }
        ael.Use(ref.component("paths")) { purpose = "Resolve project/global scope paths and XDG directories" }
        ael.Use(ref.component("render")) { purpose = "Render TTY human output and progress lines" }
        ael.Use(ref.component("results")) { purpose = "Represent structured command results and application errors" }
        ael.Use(ref.component("toon")) { purpose = "Encode non-TTY results and errors as TOON" }
        ael.Use(ref.component("board")) { purpose = "Build and inspect the unified Skill Board model" }
        ael.Use(ref.component("board_ui")) { purpose = "Run the interactive TTY Skill Board" }
        ael.Use(ref.component("version")) { purpose = "Emit the compile-time version on the fast path" }
    ]
    forbids = [
        ael.Forbid(ref.component("style")) { reason = "Entrypoint must not render styled output directly" }
    ]
}

cli_parse = ael.Component("cli_parse") {
    title = "CLI Argument Parser & Help"
    statement = "Strict argv parser for root, sync, link, list, show, doctor, enable, disable, and source subcommands with per-command help, flag whitelists (--fields, --filter, --strict, --prune-all, --replace, --keep-link, --reset, --dry-run), --fields validation, illegal-flag validation before help, and --version fast-path detection."
    uses = [
        ael.Use(ref.component("results")) { purpose = "Return structured usage errors with exit code 2" }
    ]
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Argument parsing must not invoke the entrypoint" }
        ael.Forbid(ref.component("commands")) { reason = "Argument parsing must not execute application use cases" }
        ael.Forbid(ref.component("sources")) { reason = "Argument parsing must not perform git I/O" }
        ael.Forbid(ref.component("links")) { reason = "Argument parsing must not mutate symlinks" }
        ael.Forbid(ref.component("render")) { reason = "Argument parsing must not render command output" }
        ael.Forbid(ref.component("toon")) { reason = "Argument parsing must not encode output documents" }
        ael.Forbid(ref.component("board_ui")) { reason = "Argument parsing must not depend on interactive UI" }
        ael.Forbid(ref.component("style")) { reason = "Argument parsing must not depend on presentation constants" }
    ]
}

commands = ael.Component("commands") {
    title = "Application Command Use Cases"
    statement = "Orchestrates offline link reconciliation shared with sync, bounded-parallel multi-source updates with single config persistence, skill-level change summaries, upstream path relocation hints for doctor and links, dry-run link/sync previews, show across project/global scopes with cache and SKILL.md metadata, partial-failure source updates with explicit --reset, list (with --filter), enable (with selective --all hints and --replace), disable (with --keep-link), doctor (severity-graded problems, --global scope, --strict), source management, Home View, and Skill Board build/commit across config, sources, scanner, links, board, paths, and render progress seams."
    uses = [
        ael.Use(ref.component("config")) { purpose = "Read and atomically persist declarations and global config" }
        ael.Use(ref.component("paths")) { purpose = "Resolve scope directories and display paths" }
        ael.Use(ref.component("sources")) { purpose = "Clone, update, list, and remove cached git sources" }
        ael.Use(ref.component("scanner")) { purpose = "Discover available skills in cached sources" }
        ael.Use(ref.component("links")) { purpose = "Create, inspect, and prune managed skill symlinks" }
        ael.Use(ref.component("board")) { purpose = "Build Skill Board rows and validate atomic commit plans" }
        ael.Use(ref.component("results")) { purpose = "Construct typed result DTOs" }
        ael.Use(ref.component("render")) { purpose = "Report streaming progress and warnings" }
    ]
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Use cases must not depend on the entrypoint" }
        ael.Forbid(ref.component("cli_parse")) { reason = "Use cases receive validated arguments and must not parse argv" }
        ael.Forbid(ref.component("toon")) { reason = "Use cases return structured results; encoding belongs to main/toon" }
        ael.Forbid(ref.component("board_ui")) { reason = "Use cases must not depend on interactive UI rendering" }
        ael.Forbid(ref.component("style")) { reason = "Use cases must not depend on presentation constants" }
    ]
    preserves = [ref.invariant("empty-declaration-prune-guard")]
}

config = ael.Component("config") {
    title = "Declaration Model & Config Store"
    statement = "Declarative skill schema (name, repo, path), JSON validation, duplicate-name rejection, and atomic .skill-manager.json plus global config persistence."
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Domain model must not depend on the entrypoint" }
        ael.Forbid(ref.component("commands")) { reason = "Domain model must not depend on command orchestration" }
        ael.Forbid(ref.component("cli_parse")) { reason = "Domain model must not depend on argv parsing" }
        ael.Forbid(ref.component("sources")) { reason = "Domain model must not depend on git cache I/O" }
        ael.Forbid(ref.component("links")) { reason = "Domain model must not depend on symlink operations" }
        ael.Forbid(ref.component("render")) { reason = "Domain model must not depend on presentation layer" }
        ael.Forbid(ref.component("toon")) { reason = "Domain model must not depend on output encoding" }
        ael.Forbid(ref.component("board_ui")) { reason = "Domain model must not depend on interactive UI" }
        ael.Forbid(ref.component("style")) { reason = "Domain model must not depend on presentation constants" }
    ]
    preserves = [ref.invariant("unique-single-segment-skill-names")]
}

paths = ael.Component("paths") {
    title = "Scope & XDG Path Resolution"
    statement = "Resolves project and global scope paths, .agents/skills link roots, XDG config and cache directories, and display-path abbreviations."
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Path resolution is a leaf utility without entrypoint coupling" }
        ael.Forbid(ref.component("commands")) { reason = "Path resolution must not depend on command orchestration" }
        ael.Forbid(ref.component("cli_parse")) { reason = "Path resolution must not depend on argv parsing" }
        ael.Forbid(ref.component("sources")) { reason = "Path resolution must not depend on git cache operations" }
        ael.Forbid(ref.component("links")) { reason = "Path resolution must not depend on symlink operations" }
        ael.Forbid(ref.component("render")) { reason = "Path resolution must not depend on presentation" }
        ael.Forbid(ref.component("toon")) { reason = "Path resolution must not depend on output encoding" }
        ael.Forbid(ref.component("board_ui")) { reason = "Path resolution must not depend on interactive UI" }
        ael.Forbid(ref.component("style")) { reason = "Path resolution must not depend on presentation constants" }
    ]
}

sources = ael.Component("sources") {
    title = "Git Source Cache"
    statement = "Clones, pulls, detects dirty/untracked changes, hard-resets sources to upstream (reattaching detached HEAD), manages sparse blobless git source caches in the XDG cache directory, exposes pure per-repo helpers for bounded parallel callers, queries remote HEAD via read-only git ls-remote, summarizes skill-level commit changes from local git diff, and records HEAD commits in global config."
    uses = [
        ael.Use(ref.component("config")) { purpose = "Read and persist source commit records" }
        ael.Use(ref.component("paths")) { purpose = "Resolve the source cache root" }
    ]
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Source cache operations must stay independent of the entrypoint" }
        ael.Forbid(ref.component("commands")) { reason = "Source cache operations must stay independent of CLI use cases" }
        ael.Forbid(ref.component("cli_parse")) { reason = "Source cache must not parse argv" }
        ael.Forbid(ref.component("scanner")) { reason = "Git cache operations must not depend on skill discovery" }
        ael.Forbid(ref.component("links")) { reason = "Source cache must not mutate symlinks" }
        ael.Forbid(ref.component("board")) { reason = "Source cache must not depend on board planning" }
        ael.Forbid(ref.component("render")) { reason = "Source cache must not emit formatted presentation output directly" }
        ael.Forbid(ref.component("toon")) { reason = "Source cache must not encode output documents" }
        ael.Forbid(ref.component("board_ui")) { reason = "Source cache must not depend on interactive UI" }
        ael.Forbid(ref.component("style")) { reason = "Source cache must not depend on presentation constants" }
    ]
}

scanner = ael.Component("scanner") {
    title = "SKILL.md Discovery Scanner"
    statement = "Walks cached source checkouts to discover SKILL.md entries with default hidden/noise/internal filtering, skill-root truncation, and --all opt-out."
    uses = [
        ael.Use(ref.component("config")) { purpose = "Share declaration types and default scan semantics" }
    ]
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Scanner must not depend on the entrypoint" }
        ael.Forbid(ref.component("commands")) { reason = "Scanner must not depend on command orchestration" }
        ael.Forbid(ref.component("cli_parse")) { reason = "Scanner must not parse argv" }
        ael.Forbid(ref.component("sources")) { reason = "Scanner operates on an already cached checkout without git I/O" }
        ael.Forbid(ref.component("links")) { reason = "Scanner must not mutate symlinks" }
        ael.Forbid(ref.component("board")) { reason = "Scanner must not depend on board planning" }
        ael.Forbid(ref.component("render")) { reason = "Scanner must not depend on presentation" }
        ael.Forbid(ref.component("toon")) { reason = "Scanner must not encode output documents" }
        ael.Forbid(ref.component("board_ui")) { reason = "Scanner must not depend on interactive UI" }
        ael.Forbid(ref.component("style")) { reason = "Scanner must not depend on presentation constants" }
    ]
}

links = ael.Component("links") {
    title = "Skill Symlink Manager"
    statement = "Creates, retargets, inspects, and prunes managed .agents/skills/<name> symlinks pointing into the source cache while preserving external symlinks and real entries, reporting skip reasons (existing directory or external symlink target), reading actual link targets, and computing write-free link previews for dry-run commands."
    uses = [
        ael.Use(ref.component("config")) { purpose = "Inspect declared skill names and target source paths" }
        ael.Use(ref.component("paths")) { purpose = "Join skills roots and symlink targets" }
    ]
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Link primitives must remain independent of the entrypoint" }
        ael.Forbid(ref.component("commands")) { reason = "Link primitives must remain independent of command orchestration" }
        ael.Forbid(ref.component("cli_parse")) { reason = "Link primitives must not parse argv" }
        ael.Forbid(ref.component("sources")) { reason = "Link primitives must not run git operations" }
        ael.Forbid(ref.component("scanner")) { reason = "Link primitives must not depend on skill discovery" }
        ael.Forbid(ref.component("board")) { reason = "Link primitives must not depend on board planning" }
        ael.Forbid(ref.component("render")) { reason = "Link primitives must not depend on presentation" }
        ael.Forbid(ref.component("toon")) { reason = "Link primitives must not encode output documents" }
        ael.Forbid(ref.component("board_ui")) { reason = "Link primitives must not depend on interactive UI" }
        ael.Forbid(ref.component("style")) { reason = "Link primitives must not depend on presentation constants" }
    ]
    preserves = [ref.invariant("sync-never-overwrites-external-entries")]
}

board = ael.Component("board") {
    title = "Skill Board Model & Planner"
    statement = "Pure data model for the unified Skill Board: row grouping by source, cross-scope overlap/conflict markers, selection counts, and atomic enable/disable BoardPlan validation."
    uses = [
        ael.Use(ref.component("config")) { purpose = "Read skill declarations to pair rows and detect name/source conflicts" }
    ]
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Board planning must remain a pure core decoupled from the entrypoint" }
        ael.Forbid(ref.component("commands")) { reason = "Board planning must remain decoupled from command side effects" }
        ael.Forbid(ref.component("cli_parse")) { reason = "Board planning must not parse argv" }
        ael.Forbid(ref.component("sources")) { reason = "Board model operates on pre-scanned snapshots without git I/O" }
        ael.Forbid(ref.component("scanner")) { reason = "Board model operates on pre-scanned snapshots without filesystem scanning" }
        ael.Forbid(ref.component("links")) { reason = "Board model plans changes without mutating symlinks" }
        ael.Forbid(ref.component("render")) { reason = "Board model must not depend on presentation rendering" }
        ael.Forbid(ref.component("toon")) { reason = "Board model must not encode output documents" }
        ael.Forbid(ref.component("board_ui")) { reason = "Board model must not depend on interactive UI" }
        ael.Forbid(ref.component("style")) { reason = "Board model must not depend on presentation constants" }
    ]
    preserves = [ref.invariant("board-plan-validated-before-write")]
}

results = ael.Component("results") {
    title = "Structured Result DTOs"
    statement = "Typed command result and error records shared by TOON encoding, TTY renderers, and command use cases, including LinkRunResult, failed-source error/recovery fields, and discarded reset entries."
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Result DTOs are leaf data contracts" }
        ael.Forbid(ref.component("commands")) { reason = "Result DTOs must not depend on command orchestration" }
        ael.Forbid(ref.component("cli_parse")) { reason = "Result DTOs must not depend on argv parsing" }
        ael.Forbid(ref.component("sources")) { reason = "Result DTOs must not perform git side effects" }
        ael.Forbid(ref.component("links")) { reason = "Result DTOs must not mutate symlinks" }
        ael.Forbid(ref.component("render")) { reason = "Result DTOs must not depend on presentation" }
        ael.Forbid(ref.component("toon")) { reason = "Result DTOs must not depend on output encoding" }
        ael.Forbid(ref.component("board_ui")) { reason = "Result DTOs must not depend on interactive UI" }
        ael.Forbid(ref.component("style")) { reason = "Result DTOs must not depend on presentation constants" }
    ]
}

toon = ael.Component("toon") {
    title = "TOON Encoder for Non-TTY Output"
    statement = "Encodes structured results and errors as Token-Oriented Object Notation with minimal default fields, precomputed summaries (including accurate cached-source counts), content truncation with scope-aware and invocation-preserving help, doctor severity columns, source warnings, skipped-link reasons, offline link run documents, dry-run link/sync documents with preview actions, optional source changes, show documents with scopes/sources/skill metadata, failed-source recovery help, reset discarded lists, definitive zero states, and executable help suggestions."
    uses = [
        ael.Use(ref.component("results")) { purpose = "Encode typed command results and application errors" }
    ]
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Encoder must not depend on the entrypoint" }
        ael.Forbid(ref.component("commands")) { reason = "Encoder must not execute command use cases" }
        ael.Forbid(ref.component("cli_parse")) { reason = "Encoder must not parse argv" }
        ael.Forbid(ref.component("sources")) { reason = "Encoder must not perform git I/O" }
        ael.Forbid(ref.component("links")) { reason = "Encoder must not mutate symlinks" }
        ael.Forbid(ref.component("render")) { reason = "TOON encoder must not depend on TTY rendering" }
        ael.Forbid(ref.component("board_ui")) { reason = "Encoder must not depend on interactive UI" }
        ael.Forbid(ref.component("style")) { reason = "TOON encoder must not depend on presentation constants" }
    ]
}

style = ael.Component("style") {
    title = "Terminal Style & Shared Symbols"
    statement = "Single source of truth for terminal SGR codes, paint rendering, shared UI symbols, and display width used by the TTY renderer and Skill Board."
}

render = ael.Component("render") {
    title = "TTY Human Renderer"
    statement = "Renders structured results into TTY human output: sectioned rounded tables, colored status words, CJK-aware wrapping, progress lines, NO_COLOR handling, skipped-link reasons in link outcomes, dry-run preview action words, skill change summaries on updated source rows, show sections for scopes/sources/skill files, offline link zero state, failed-source recovery summaries, replaced enable outcomes, and doctor grouping with severity columns."
    uses = [
        ael.Use(ref.component("results")) { purpose = "Format typed command result DTOs for stdout" }
        ael.Use(ref.component("paths")) { purpose = "Abbreviate display paths relative to cwd or home" }
        ael.Use(ref.component("style")) { purpose = "Share terminal styles, symbols, paint, and display width" }
    ]
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Renderer must not call back into the entrypoint" }
        ael.Forbid(ref.component("commands")) { reason = "Renderer must not execute command use cases" }
        ael.Forbid(ref.component("cli_parse")) { reason = "Renderer must not parse argv" }
        ael.Forbid(ref.component("sources")) { reason = "Renderer must not perform git I/O" }
        ael.Forbid(ref.component("links")) { reason = "Renderer must not mutate symlinks" }
        ael.Forbid(ref.component("toon")) { reason = "TTY renderer must not depend on TOON encoding" }
        ael.Forbid(ref.component("board_ui")) { reason = "TTY renderer must not depend on interactive UI" }
    ]
}

board_ui = ael.Component("board_ui") {
    title = "Interactive Skill Board UI"
    statement = "Full-screen TTY Skill Board built on pkg/tui, pkg/terminal, and pkg/ansi: source-grouped rows, live filtering, Space toggling with same-name exclusivity, unsaved +N −M preview, atomic Enter submit, and Esc/Ctrl-C cancellation."
    uses = [
        ael.Use(ref.component("board")) { purpose = "Display board sections, row states, descriptions, and cross-scope markers" }
        ael.Use(ref.component("style")) { purpose = "Share cross-scope markers, separators, and display width" }
    ]
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Board UI must not invoke the entrypoint" }
        ael.Forbid(ref.component("commands")) { reason = "Board UI must not execute command handlers directly" }
        ael.Forbid(ref.component("cli_parse")) { reason = "Board UI must not parse argv" }
        ael.Forbid(ref.component("sources")) { reason = "Board UI must not run git operations" }
        ael.Forbid(ref.component("links")) { reason = "Board UI must not mutate symlinks" }
        ael.Forbid(ref.component("render")) { reason = "Board UI renders through pkg/tui, not the line renderer" }
        ael.Forbid(ref.component("toon")) { reason = "Board UI must not encode TOON documents" }
    ]
}

version = ael.Component("version") {
    title = "Compile-Time Version Constant"
    statement = "Single compile-time version constant generated from v* git tags or SKILL_MANAGER_VERSION and read before any disk or config I/O on the --version fast path."
    forbids = [
        ael.Forbid(ref.component("main")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("commands")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("cli_parse")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("config")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("paths")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("sources")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("scanner")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("links")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("board")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("results")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("toon")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("render")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("board_ui")) { reason = "Version constant is a leaf with no dependencies" }
        ael.Forbid(ref.component("style")) { reason = "Version constant is a leaf with no dependencies" }
    ]
}

tooling = ael.Component("tooling") {
    title = "Repository Guardrails & Verification Scripts"
    statement = "Zero-dependency Python scripts for repository linting, agent pre-tool guards, directory test routing, and fix falsification."
}

# ── Ownership Bindings ────────────────────────────────────────────────────────

bind_main = impl.Bind(ref.component("main")) {
    owns = [impl.glob("src/main.blood")]
}
bind_cli_parse = impl.Bind(ref.component("cli_parse")) {
    owns = [
        impl.glob("src/cli_parse.blood")
        impl.glob("src/cli_parse_tests.blood")
    ]
}
bind_commands = impl.Bind(ref.component("commands")) {
    owns = [
        impl.glob("src/commands.blood")
        impl.glob("src/commands_tests.blood")
    ]
}
bind_config = impl.Bind(ref.component("config")) {
    owns = [impl.glob("src/config.blood")]
}
bind_paths = impl.Bind(ref.component("paths")) {
    owns = [impl.glob("src/paths.blood")]
}
bind_sources = impl.Bind(ref.component("sources")) {
    owns = [
        impl.glob("src/sources.blood")
        impl.glob("src/sources_tests.blood")
    ]
}
bind_scanner = impl.Bind(ref.component("scanner")) {
    owns = [
        impl.glob("src/scanner.blood")
        impl.glob("src/scanner_tests.blood")
    ]
}
bind_links = impl.Bind(ref.component("links")) {
    owns = [
        impl.glob("src/links.blood")
        impl.glob("src/links_tests.blood")
    ]
}
bind_board = impl.Bind(ref.component("board")) {
    owns = [
        impl.glob("src/board.blood")
        impl.glob("src/board_tests.blood")
    ]
}
bind_results = impl.Bind(ref.component("results")) {
    owns = [impl.glob("src/results.blood")]
}
bind_toon = impl.Bind(ref.component("toon")) {
    owns = [
        impl.glob("src/toon.blood")
        impl.glob("src/toon_tests.blood")
    ]
}
bind_render = impl.Bind(ref.component("render")) {
    owns = [
        impl.glob("src/render.blood")
        impl.glob("src/render_tests.blood")
    ]
}
bind_board_ui = impl.Bind(ref.component("board_ui")) {
    owns = [
        impl.glob("src/board_ui.blood")
        impl.glob("src/board_ui_tests.blood")
    ]
}
bind_version = impl.Bind(ref.component("version")) {
    owns = [impl.glob("src/version.blood")]
}
bind_style = impl.Bind(ref.component("style")) {
    owns = [impl.glob("src/style.blood")]
}
bind_tooling = impl.Bind(ref.component("tooling")) {
    owns = [impl.glob("scripts/*.py")]
}

# ── Architectural Decisions (migrated from docs/adr/0001..0013) ───────────────

dec_symlink_not_copy = ael.Decision("symlink-not-copy") {
    title = "Expose skills via symlinks rather than copies"
    statement = "Project .agents/skills/<name> entries are symlinks into the shared source cache rather than copied files."
    rationale = "Keeps skill content pinned to the source cache HEAD with zero divergent project copies and aligns with keeping global state minimal while enabling per project."
    rejected_alternatives = {
        "copy-files": "Leaves stale copies after every source update and duplicates skill files across projects."
    }
    governs = [ref.component("links")]
}

dec_sources_derived = ael.Decision("sources-derived-from-declarations") {
    title = "Derive required sources from skill declarations"
    statement = ".skill-manager.json declares only skills (name, repo, path) without a separate sources registry; sync derives required sources from declarations while source commands operate on the shared global cache."
    rationale = "Avoids split-brain state between declared repos without skills and skills referencing unregistered repos; global source cache commands stay orthogonal."
    governs = [ref.component("config"), ref.component("sources"), ref.component("commands")]
}

dec_explicit_name = ael.Decision("explicit-skill-name") {
    title = "Require explicit single-segment skill name"
    statement = "Every declared skill carries an explicit single-path-segment name used as the .agents/skills/<name> symlink name, rejecting duplicates."
    rationale = "Deriving names from path tail or repo name is ambiguous for root skills (path '.') and collides across repos; identity remains (name, repo, path)."
    rejected_alternatives = {
        "derive-from-path": "Ambiguous for root-level skills (path='.') and cannot disambiguate same-named skills across repos."
    }
    governs = [ref.component("config"), ref.component("links")]
}

dec_sync_reconcile = ael.Decision("sync-reconcile-managed-links") {
    title = "Sync reconciles managed symlinks while preserving external entries"
    statement = "sync creates, updates, and prunes symlinks in .agents/skills/ whose targets lie inside the source cache, without touching external symlinks or non-symlink entries. The reconcile step is shared with the pure-offline link command (sync = update declared sources + reconcile_links); link never runs git or network subprocesses, links cached sources best-effort, records missing cached sources as warnings, skips pruning while any declared source is missing, and exits 1 with a sync hint."
    rationale = "Removing or switching a declared skill in .skill-manager.json on one machine must take effect on another machine after sync, while offline repair and declaration edits must not need network access or duplicate pulls. Ownership is determined unambiguously by whether the symlink target resolves inside the source cache root, avoiding separate ownership metadata while keeping user-created links and local directories intact."
    rejected_alternatives = {
        "add-only-sync": "Leaves stale managed symlinks behind when declarations are removed or switched on another machine."
        "delete-all-undeclared": "Risks deleting user-created external symlinks or local skill directories not managed by skill-manager."
        "link-clones-missing": "Mixes network I/O into the offline reconcile path and makes link fail rather than reporting every missing cached source at once."
    }
    governs = [ref.component("links"), ref.component("commands")]
}

dec_partial_failure_reset = ael.Decision("source-update-partial-failure-and-reset") {
    title = "Source updates isolate failures and cache reset is explicit"
    statement = "source update and sync record a failed source row with error and recovery command, continue with remaining sources, still link skills from successful sources in sync, skip prune when any source fails, summarize failure counts with recovery commands, and exit 1. Dirty or detached caches are repaired only through explicit source update --reset [repo], which lists discarded dirty/untracked entries before running git fetch, git reset --hard FETCH_HEAD, git clean -fd, detached-HEAD reattachment, and sparse materialization recomputation; doctor points cache_dirty and cache_detached_head fixes at it."
    rationale = "One dirty cache must not block the rest of a topgrade or full sync, and uncommitted local work must never be discarded silently; explicit reset gives agents and users a deterministic repair command."
    rejected_alternatives = {
        "fail-fast-update": "Lets one dirty cache abort the entire batch and leaves remaining sources and links stale."
        "auto-reset-on-pull-failure": "Silently discards uncommitted local changes without explicit opt-in."
    }
    governs = [ref.component("commands"), ref.component("sources"), ref.component("results"), ref.component("toon"), ref.component("render"), ref.component("main")]
}

dec_step_declarations = ael.Decision("single-step-declarations-and-prune-guard") {
    title = "Single-step declaration edits align with the Skill Board and guard bulk pruning"
    statement = "enable --replace atomically swaps a same-name declaration in the same scope to another source or path and retargets its managed link while cross-scope conflicts still reject the batch; disable --keep-link removes only the declaration and keeps the on-disk link or directory; sync and link refuse to prune >=5 stale managed links when the declaration list is empty unless --prune-all is passed."
    rationale = "Agents and users editing declarations from the CLI need the same one-step source swap the Skill Board offers, a way to drop external links from declarations without touching disk, and protection against accidental mass pruning when declarations disappear (for example after a bad merge)."
    rejected_alternatives = {
        "enable-auto-pull": "Mixes network cache updates into declaration commands; network updates stay in source update and sync."
        "manual-json-edit": "Forces hand edits of .skill-manager.json for swaps and external-link declaration cleanup."
    }
    governs = [ref.component("cli_parse"), ref.component("commands"), ref.component("results"), ref.component("toon"), ref.component("render")]
}

dec_scan_filtering = ael.Decision("source-scan-filtering") {
    title = "Default source scan filtering with skill-root truncation and --all escape hatch"
    statement = "Source scanning skips dot-directories, build/vendor dirs (node_modules, dist, build, __pycache__), and metadata.internal skills by default, stops descending below a SKILL.md root, and exposes --all to opt out."
    rationale = "Prevents archived or internal skills and build artifacts in monorepo sources from polluting available-skills and enable flows."
    governs = [ref.component("scanner"), ref.component("commands")]
}

dec_global_home_scope = ael.Decision("global-skills-home-as-project") {
    title = "Treat $HOME as the global skill scope"
    statement = "--global targets $HOME/.skill-manager.json and $HOME/.agents/skills using the same schema and link mechanics as a project scope."
    rationale = "Unifies project and global skill management under one model without introducing a second config format or link layout."
    governs = [ref.component("paths"), ref.component("config"), ref.component("commands")]
}

dec_batch_ops = ael.Decision("batch-enable-disable") {
    title = "Support batch enable/disable with structured per-item results"
    statement = "enable and disable accept multiple targets in one non-interactive invocation and return per-item structured outcomes; they never prompt."
    rationale = "Avoids repeated CLI startup and supports scripting and AFK agents with consistent TOON and human output."
    governs = [ref.component("cli_parse"), ref.component("commands"), ref.component("results")]
}

dec_blood_native_binary = ael.Decision("blood-native-binary") {
    title = "Distribute native Blood binaries via GitHub Releases"
    statement = "The CLI is compiled with Blood v0.0.30 into prebuilt GitHub Release binaries for Linux x86_64, Linux arm64, and macOS arm64, checksummed in SHA256SUMS.txt and installed through scripts/install.sh, GitHub Releases, or mise's github backend. Version comes from v* git tags via scripts/gen-version.sh; PyPI publishing is removed."
    rationale = "Matches the single native binary distribution model, removes the Python runtime, and avoids maintaining platform wheels for a native tool."
    rejected_alternatives = {
        "pypi-wheels": "Maintains Python packaging and platform wheel infrastructure for a native binary tool."
        "source-only-install": "Forces every user to install the Blood toolchain and clang just to use the CLI."
    }
    governs = [ref.component("version"), ref.component("main")]
}

dec_axi_toon = ael.Decision("axi-toon-non-tty-and-home-view") {
    title = "AXI pure TOON non-TTY track with Home View"
    statement = "Non-TTY stdout always emits one pure TOON document with minimal default schemas, precomputed summary fields, 500-character truncation with --full escape, definitive zero states, and executable help suggestions. Bare non-TTY skill-manager returns the Home View (bin, description, scope, summary, skills, help). Errors emit TOON to stdout with exit codes 0 (success/no-op), 1 (business error), or 2 (usage error). There is no --json flag."
    rationale = "Gives agents one stable, token-efficient machine contract without flag discovery or a second JSON surface, while TTY users keep human tables."
    rejected_alternatives = {
        "json-envelope": "Adds a second encoder/parser contract for the same fields."
        "flag-selectable-format": "Requires agents to discover and pass a flag; stdout TTY detection already selects the audience."
    }
    governs = [ref.component("toon"), ref.component("results"), ref.component("main"), ref.component("commands"), ref.component("render")]
}

dec_doctor_severity = ael.Decision("doctor-severity-and-strict-exit") {
    title = "Doctor grades problems as error or info and gates exit codes behind --strict"
    statement = "doctor attaches severity error or info to every problem: undeclared symlinks pointing outside the source cache (unmanaged_link) and orphan_source_registered are info, while other findings remain error. doctor exits 0 by default and --strict exits 1 only when an error-severity problem is present; --global checks only the global declaration, config, and cache."
    rationale = "Separates actionable breakage from benign external links and cross-project sources so agent scripts have a deterministic gate without breaking read-only diagnostic exit expectations, and avoids scanning unrelated project files during global checks."
    governs = [ref.component("cli_parse"), ref.component("commands"), ref.component("results"), ref.component("toon"), ref.component("render"), ref.component("main")]
}

dec_skill_board = ael.Decision("skill-board") {
    title = "Single interactive Skill Board replaces separate enable/disable pickers"
    statement = "Bare skill-manager in a TTY opens the unified Skill Board; checked state is normalized into an atomic BoardPlan validated before any disk write. Non-TTY bare invocation returns Home View instead. enable and disable are batch commands only; their interactive pickers are removed and no-argument calls fail with a migration hint."
    rationale = "Presents enabling, disabling, and same-name source switching in one screen, keeps enable/disable prompt-free for agents, and removes a redundant TUI surface."
    rejected_alternatives = {
        "board-subcommand": "Adds an unnecessary verb when bare invocation already expresses managing the current scope."
        "write-on-toggle": "A single mispress mutates config and source-switching briefly leaves duplicate names."
        "enable-disable-pickers": "Duplicates selection UI across three entry points and breaks the no-prompt AXI contract for enable/disable."
    }
    governs = [ref.component("board"), ref.component("board_ui"), ref.component("main"), ref.component("commands"), ref.component("cli_parse")]
}

dec_phase3_observability = ael.Decision("agent-ux-observability") {
    title = "Actionable relocation hints, bounded parallel source updates, change summaries, show, and dry-run previews"
    statement = "doctor declared_path_invalid and link/sync missing-target outcomes scan the same repo cache and report the unique relocated path with the executable enable --replace command, or list multiple candidates without guessing; multi-source source update and sync run per-repo git work through a bounded task pool and persist global config once in alphabetical repo order; updated sources carry skill-level added/modified/removed summaries computed from local git diff; show <name> renders both scopes, actual readlink targets, cache HEAD/commit time/dirty state, SKILL.md frontmatter, and top-level entries with declared:false for undeclared disk or cache matches; link and sync accept --dry-run to preview actions with zero writes and sync dry-run uses read-only git ls-remote."
    rationale = "Agents and users need one-step answers for moved skills, parallel updates that stay deterministic, visibility into what changed per source, a single detail command instead of five inspection commands, and a safe preview path for link and sync without mutating config, cache, or symlinks."
    rejected_alternatives = {
        "auto-rewrite-declarations": "Silently editing declarations hides upstream path moves and can point at the wrong same-name skill when multiple candidates exist."
        "shared-config-writes-in-workers": "Concurrent workers mutating global config race with each other and break deterministic output; main-thread aggregation keeps alphabetically ordered, single-write persistence."
        "show-with-scope-flag": "A --global-only show hides the cross-scope picture agents need to debug conflicts; --global remains a no-op warning."
        "network-dry-run-fetch": "Fetching during sync --dry-run mutates the local cache; read-only ls-remote previews remote movement without writes."
    }
    governs = [ref.component("cli_parse"), ref.component("commands"), ref.component("sources"), ref.component("links"), ref.component("results"), ref.component("toon"), ref.component("render"), ref.component("main")]
}

# ── Invariants & Constraints ──────────────────────────────────────────────────

inv_sync_non_destructive = ael.Invariant("sync-never-overwrites-external-entries") {
    title = "Sync preserves external symlinks and non-symlink entries"
    statement = "sync and link creation reconcile symlinks pointing inside the source cache (updating retargeted links and pruning undeclared managed links) while never deleting or overwriting external symlinks or real directories or files in .agents/skills/, and skipped collisions report a reason naming the existing entry or external target."
    category = "safety"
    scope = [ref.component("links"), ref.component("commands")]
}

inv_board_atomic_commit = ael.Invariant("board-plan-validated-before-write") {
    title = "Skill board validates full plan before mutating config or links"
    statement = "Duplicate checked names or cross-scope conflicting sources reject the entire BoardPlan before .skill-manager.json or .agents/skills/ is modified."
    category = "consistency"
    scope = [ref.component("board"), ref.component("commands")]
}

inv_empty_decl_prune_guard = ael.Invariant("empty-declaration-prune-guard") {
    title = "Bulk prune with empty declarations requires --prune-all"
    statement = "When a scope declares zero skills and find_stale_managed_links finds >=5 managed links, sync and link refuse with prune_refused unless --prune-all is passed."
    category = "safety"
    scope = [ref.component("commands")]
}

inv_unique_skill_names = ael.Invariant("unique-single-segment-skill-names") {
    title = "Declared skill names are unique single path segments"
    statement = "Within a scope's .skill-manager.json, every skill name is a single path segment and no two declarations share the same name."
    category = "consistency"
    scope = [ref.component("config")]
}

con_offline_tests = ael.Constraint("offline-deterministic-tests") {
    title = "Test suite runs offline with isolated HOME/XDG"
    statement = "Blood integration tests and the verify-skill-manager harness run without network access by isolating HOME/XDG in temporary directories and using local bare git fixtures."
    category = "policy"
    scope = [ref.component("commands"), ref.component("sources"), ref.component("scanner")]
}

bind_inv_sync = impl.Bind(ref.invariant("sync-never-overwrites-external-entries")) {
    verified_by = [
        impl.file("src/links_tests.blood")
        impl.file(".agents/skills/verify-skill-manager/features/sync-and-links.md")
    ]
}
bind_inv_board = impl.Bind(ref.invariant("board-plan-validated-before-write")) {
    verified_by = [
        impl.file("src/board_tests.blood")
        impl.file(".agents/skills/verify-skill-manager/features/skill-board.md")
    ]
}
bind_inv_prune = impl.Bind(ref.invariant("empty-declaration-prune-guard")) {
    verified_by = [
        impl.file("src/commands_tests.blood")
        impl.file(".agents/skills/verify-skill-manager/features/sync-and-links.md")
    ]
}
bind_inv_names = impl.Bind(ref.invariant("unique-single-segment-skill-names")) {
    verified_by = [
        impl.file("src/scanner_tests.blood")
        impl.file(".agents/skills/verify-skill-manager/features/enable-and-disable.md")
    ]
}
bind_con_offline = impl.Bind(ref.constraint("offline-deterministic-tests")) {
    verified_by = [
        impl.file("src/sources_tests.blood")
        impl.file(".agents/skills/verify-skill-manager/features/README.md")
    ]
}
