# Domain Docs

工程协作使用本仓库的领域词表与架构规格。

## Before exploring, read these

- **`GLOSSARY.md`** — canonical domain vocabulary
- **`.ael/`** — architecture spec and invariants

## Use the glossary's vocabulary

输出中的领域概念使用 `GLOSSARY.md` 定义的术语；`_Avoid_` 列出的同义词不可使用。概念缺失时先判断是否在生造语言，真实缺口交给 `/domain-modeling`。

## Respect `.ael/` decisions and boundaries

架构决策、组件边界与不变量位于 `.ael/system.k`。拟改方案与激活的 `Decision`、`Invariant` 或 `Forbid` 冲突时显式上报，不静默覆盖。
