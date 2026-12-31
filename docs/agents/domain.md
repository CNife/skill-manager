---
description: 领域词汇表消费与架构决策遵循方式
---

# Domain Docs

How engineering workflows should consume this repo's domain glossary and architecture spec when exploring the codebase.

## Before exploring, read these

- **`GLOSSARY.md`** at the repo root — canonical domain vocabulary
- **`.ael/`** — architecture spec (`ael map`, `ael contract <file>`, `ael history <entity>`)

## Use the glossary's vocabulary

When your output names a domain concept (issue title, refactor proposal, hypothesis, test name), use the term as defined in `GLOSSARY.md`. Synonyms under `_Avoid_` are out of bounds.

If the concept isn't in the glossary yet — either inventing language the project doesn't use (reconsider), or a real gap (note it for `/domain-modeling`).

## Respect `.ael/` decisions and boundaries

Architecture decisions, component boundaries, and invariants live in `.ael/system.k` (verified via `ael check --strict --depth`). If a proposed change contradicts an active `Decision`, `Invariant`, or `Forbid`, surface it explicitly rather than overriding it silently.
