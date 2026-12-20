import ael
import ael.impl as impl
import ael.ref as ref

# ── Components ────────────────────────────────────────────────────────────────

cli = ael.Component("cli") {
    title = "CLI Orchestration & Entrypoint"
    statement = "Typer command surface, bare-invocation skill board routing, and imperative orchestration of sync, enable, disable, doctor, and source subcommands."
    uses = [
        ael.Use(ref.component("config")) { purpose = "Read and atomically persist project/global skill declarations" }
        ael.Use(ref.component("paths")) { purpose = "Resolve XDG cache and project/global scope directories" }
        ael.Use(ref.component("sources")) { purpose = "Manage git source cache and scan available skills" }
        ael.Use(ref.component("links")) { purpose = "Create, inspect, and remove skill symlinks" }
        ael.Use(ref.component("board")) { purpose = "Build skill board rows and validate atomic enable/disable plans" }
        ael.Use(ref.component("picker")) { purpose = "Run interactive TTY pickers and the skill board TUI" }
        ael.Use(ref.component("render")) { purpose = "Render human-track Rich output and non-TTY text output" }
        ael.Use(ref.component("results")) { purpose = "Construct structured command result DTOs for text and JSON output" }
    ]
}

config = ael.Component("config") {
    title = "Declaration Model & Config Store"
    statement = "Declarative skill schema (name, repo, path), validation, and .skill-manager.json persistence."
    forbids = [
        ael.Forbid(ref.component("cli")) { reason = "Domain model must not depend on CLI orchestration" }
        ael.Forbid(ref.component("picker")) { reason = "Domain model must not depend on interactive TUI" }
        ael.Forbid(ref.component("render")) { reason = "Domain model must not depend on presentation layer" }
    ]
    preserves = [ref.invariant("unique-single-segment-skill-names")]
}

paths = ael.Component("paths") {
    title = "Scope & XDG Path Resolution"
    statement = "Resolves project scope, global ($HOME) scope, .agents/skills link root, and XDG cache paths."
    forbids = [
        ael.Forbid(ref.component("cli")) { reason = "Path resolution is a leaf utility without CLI coupling" }
        ael.Forbid(ref.component("picker")) { reason = "Path resolution must not depend on UI" }
        ael.Forbid(ref.component("render")) { reason = "Path resolution must not depend on presentation" }
    ]
}

sources = ael.Component("sources") {
    title = "Git Source Cache & Skill Scanner"
    statement = "Manages cached git repositories and scans SKILL.md entries with default filtering and skill-root truncation."
    uses = [
        ael.Use(ref.component("config")) { purpose = "Use canonical repo identifiers and skill declaration types" }
    ]
    forbids = [
        ael.Forbid(ref.component("cli")) { reason = "Source cache operations must stay independent of CLI commands" }
        ael.Forbid(ref.component("picker")) { reason = "Source cache must not depend on interactive TUI" }
        ael.Forbid(ref.component("render")) { reason = "Source cache must not emit formatted presentation output directly" }
    ]
}

links = ael.Component("links") {
    title = "Skill Symlink Manager"
    statement = "Creates, inspects, and removes .agents/skills/<name> symlinks pointing into the source cache."
    uses = [
        ael.Use(ref.component("config")) { purpose = "Inspect declared skill names and target source paths" }
    ]
    forbids = [
        ael.Forbid(ref.component("cli")) { reason = "Link primitives must remain independent of CLI orchestration" }
        ael.Forbid(ref.component("picker")) { reason = "Link primitives must not depend on interactive TUI" }
        ael.Forbid(ref.component("render")) { reason = "Link primitives must not depend on presentation" }
    ]
    preserves = [ref.invariant("sync-never-overwrites-external-entries")]
}

board = ael.Component("board") {
    title = "Skill Board Model & Planner"
    statement = "Pure data model for the unified skill board: row pairing, cross-scope overlap/conflict detection, and atomic BoardPlan validation."
    uses = [
        ael.Use(ref.component("config")) { purpose = "Read skill declarations to pair rows and detect name/source conflicts" }
    ]
    forbids = [
        ael.Forbid(ref.component("cli")) { reason = "Board planning must remain a pure core decoupled from CLI side effects" }
        ael.Forbid(ref.component("picker")) { reason = "Board model must not depend on prompt_toolkit/questionary UI" }
        ael.Forbid(ref.component("render")) { reason = "Board model must not depend on Rich rendering" }
        ael.Forbid(ref.component("sources")) { reason = "Board model operates on pre-scanned snapshots without git I/O" }
        ael.Forbid(ref.component("links")) { reason = "Board model plans changes without mutating symlinks" }
    ]
    preserves = [ref.invariant("board-plan-validated-before-write")]
}

results = ael.Component("results") {
    title = "Structured Result DTOs"
    statement = "Typed command result records shared by JSON output and human/non-TTY renderers."
    forbids = [
        ael.Forbid(ref.component("cli")) { reason = "Result DTOs are leaf data contracts" }
        ael.Forbid(ref.component("sources")) { reason = "Result DTOs must not perform git or filesystem side effects" }
        ael.Forbid(ref.component("links")) { reason = "Result DTOs must not mutate symlinks" }
    ]
}

render = ael.Component("render") {
    title = "Dual-Track Output Renderer"
    statement = "Renders structured results into TTY human track (Rich tables/colors) or non-TTY plain track."
    uses = [
        ael.Use(ref.component("results")) { purpose = "Format typed command result DTOs for stdout" }
    ]
    forbids = [
        ael.Forbid(ref.component("cli")) { reason = "Renderer must not call back into CLI commands" }
        ael.Forbid(ref.component("sources")) { reason = "Renderer must not perform git I/O" }
        ael.Forbid(ref.component("links")) { reason = "Renderer must not mutate symlinks" }
    ]
}

picker = ael.Component("picker") {
    title = "Interactive TUI & Skill Board View"
    statement = "TTY interactive pickers and the full-screen skill board widget built on prompt_toolkit and questionary."
    uses = [
        ael.Use(ref.component("board")) { purpose = "Display board sections, row states, and cross-scope markers" }
    ]
    forbids = [
        ael.Forbid(ref.component("cli")) { reason = "Picker UI must not invoke CLI command handlers directly" }
        ael.Forbid(ref.component("sources")) { reason = "Picker UI must not run git operations" }
        ael.Forbid(ref.component("links")) { reason = "Picker UI must not mutate symlinks" }
    ]
}

# ── Ownership Bindings ────────────────────────────────────────────────────────

bind_cli = impl.Bind(ref.component("cli")) {
    owns = [
        impl.glob("src/skill_manager/cli.py")
        impl.glob("src/skill_manager/__init__.py")
        impl.glob("src/skill_manager/__main__.py")
    ]
}
bind_config = impl.Bind(ref.component("config")) {
    owns = [impl.glob("src/skill_manager/config.py")]
}
bind_paths = impl.Bind(ref.component("paths")) {
    owns = [impl.glob("src/skill_manager/paths.py")]
}
bind_sources = impl.Bind(ref.component("sources")) {
    owns = [impl.glob("src/skill_manager/sources.py")]
}
bind_links = impl.Bind(ref.component("links")) {
    owns = [impl.glob("src/skill_manager/links.py")]
}
bind_board = impl.Bind(ref.component("board")) {
    owns = [impl.glob("src/skill_manager/board.py")]
}
bind_results = impl.Bind(ref.component("results")) {
    owns = [impl.glob("src/skill_manager/results.py")]
}
bind_render = impl.Bind(ref.component("render")) {
    owns = [impl.glob("src/skill_manager/render.py")]
}
bind_picker = impl.Bind(ref.component("picker")) {
    owns = [impl.glob("src/skill_manager/picker.py")]
}

# ── Architectural Decisions (migrated from docs/adr/0001..0013) ───────────────

dec_symlink_not_copy = ael.Decision("symlink-not-copy") {
    title = "Expose skills via symlinks rather than copies"
    statement = "Project .agents/skills/<name> entries are symlinks into the global source cache rather than copied files."
    rationale = "Keeps skill content pinned to the source cache HEAD with zero divergent project copies and aligns with keeping global state minimal while enabling per project."
    rejected_alternatives = {
        "copy-files": "Leaves stale copies after every source update and duplicates skill files across projects."
    }
    governs = [ref.component("links")]
}

dec_sources_derived = ael.Decision("sources-derived-from-declarations") {
    title = "Derive required sources from skill declarations"
    statement = ".skill-manager.json declares only skills (name, repo, path) without a separate sources registry."
    rationale = "Avoids split-brain state between declared repos without skills and skills referencing unregistered repos; global source cache commands stay orthogonal."
    governs = [ref.component("config"), ref.component("sources"), ref.component("cli")]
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
    statement = "sync creates, updates, and prunes symlinks in .agents/skills/ whose targets lie inside the source cache, without touching external symlinks or non-symlink entries."
    rationale = "Removing or switching a declared skill in .skill-manager.json on one machine must take effect on another machine after sync. Ownership is determined unambiguously by whether the symlink target resolves inside the source cache root, avoiding separate ownership metadata while keeping user-created links and local directories intact."
    rejected_alternatives = {
        "add-only-sync": "Leaves stale managed symlinks behind when declarations are removed or switched on another machine."
        "delete-all-undeclared": "Risks deleting user-created external symlinks or local skill directories not managed by skill-manager."
    }
    governs = [ref.component("cli"), ref.component("links")]
}

dec_scan_filtering = ael.Decision("source-scan-filtering") {
    title = "Default source scan filtering with skill-root truncation and --all escape hatch"
    statement = "Source scanning skips dot-directories, build/vendor dirs (node_modules, dist, build, __pycache__), and metadata.internal skills by default, stops descending below a SKILL.md root, and exposes --all to opt out."
    rationale = "Prevents archived or internal skills and build artifacts in monorepo sources from polluting available-skills and enable flows."
    governs = [ref.component("sources")]
}

dec_global_home_scope = ael.Decision("global-skills-home-as-project") {
    title = "Treat $HOME as the global skill scope"
    statement = "--global targets $HOME/.skill-manager.json and $HOME/.agents/skills using the same schema and link mechanics as a project scope."
    rationale = "Unifies project and global skill management under one model without introducing a second config format or link layout."
    governs = [ref.component("paths"), ref.component("config"), ref.component("cli")]
}

dec_batch_ops = ael.Decision("batch-enable-disable") {
    title = "Support batch enable/disable with structured per-item results"
    statement = "enable and disable accept multiple targets in one invocation and return per-item structured outcomes."
    rationale = "Avoids repeated CLI startup and supports scripting and interactive multi-select with consistent JSON and text output."
    governs = [ref.component("cli"), ref.component("results")]
}

dec_output_tracks = ael.Decision("output-tracks-by-tty") {
    title = "Split text output into TTY human track and non-TTY plain track"
    statement = "Stdout output switches between Rich-formatted human track on TTY and plain line-oriented output on non-TTY, independent of --json."
    rationale = "Preserves readable wrapping and wide-character alignment for humans via Rich without breaking pipe/script consumers or stderr redirection."
    rejected_alternatives = {
        "custom-ansi": "Duplicates terminal width, wide-char alignment, and NO_COLOR handling already solved by Rich."
    }
    governs = [ref.component("render"), ref.component("results")]
}

dec_skill_board = ael.Decision("skill-board") {
    title = "Bare invocation opens unified skill board with atomic commit"
    statement = "Running skill-manager with no subcommand in a TTY opens the unified skill board; checked state is normalized into an atomic BoardPlan validated before any disk write."
    rationale = "Lets users enable, disable, and switch skill sources in one screen while preserving non-TTY JSON contracts of enable/disable and preventing partial writes on conflict."
    rejected_alternatives = {
        "board-subcommand": "Adds an unnecessary verb when bare invocation already expresses managing the current scope."
        "write-on-toggle": "A single mispress mutates config and source-switching briefly leaves duplicate names."
    }
    governs = [ref.component("board"), ref.component("picker"), ref.component("cli")]
}

dec_packaging_release = ael.Decision("packaging-and-release") {
    title = "Tag-driven hatch-vcs versioning and PyPI Trusted Publishing as cnife-skill-manager"
    statement = "Distribution name is cnife-skill-manager (CLI remains skill-manager), version is derived from v* git tags via hatch-vcs, and publish.yml uploads via GitHub OIDC Trusted Publishing."
    rationale = "Avoids PyPI name collision without renaming the CLI, keeps tag/PyPI/__version__ single-sourced, and eliminates long-lived PyPI API tokens."
    governs = [ref.component("cli")]
}

# ── Invariants & Constraints ──────────────────────────────────────────────────

inv_sync_non_destructive = ael.Invariant("sync-never-overwrites-external-entries") {
    title = "Sync preserves external symlinks and non-symlink entries"
    statement = "sync and link creation reconcile symlinks pointing inside the source cache (updating retargeted links and pruning undeclared managed links) while never deleting or overwriting external symlinks or real directories or files in .agents/skills/."
    category = "safety"
    scope = [ref.component("links"), ref.component("cli")]
}

inv_board_atomic_commit = ael.Invariant("board-plan-validated-before-write") {
    title = "Skill board validates full plan before mutating config or links"
    statement = "Duplicate checked names or cross-scope conflicting sources reject the entire BoardPlan before .skill-manager.json or .agents/skills/ is modified."
    category = "consistency"
    scope = [ref.component("board"), ref.component("cli")]
}

inv_unique_skill_names = ael.Invariant("unique-single-segment-skill-names") {
    title = "Declared skill names are unique single path segments"
    statement = "Within a scope's .skill-manager.json, every skill name is a single path segment and no two declarations share the same name."
    category = "consistency"
    scope = [ref.component("config")]
}

con_offline_tests = ael.Constraint("offline-deterministic-tests") {
    title = "Test suite runs offline with isolated HOME/XDG"
    statement = "Automated tests run without network access by isolating HOME/XDG in temporary directories and using local git fixtures."
    category = "policy"
    scope = [ref.component("cli"), ref.component("sources")]
}

bind_inv_sync = impl.Bind(ref.invariant("sync-never-overwrites-external-entries")) {
    verified_by = [impl.file("tests/test_links.py")]
}
bind_inv_board = impl.Bind(ref.invariant("board-plan-validated-before-write")) {
    verified_by = [impl.file("tests/test_board.py")]
}
bind_inv_names = impl.Bind(ref.invariant("unique-single-segment-skill-names")) {
    verified_by = [impl.file("tests/test_duplicate_names.py")]
}
bind_con_offline = impl.Bind(ref.constraint("offline-deterministic-tests")) {
    verified_by = [impl.file("tests/test_network_behavior.py")]
}
