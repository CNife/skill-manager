# 审查规范

面向 PR diff 的审查优先级与报告边界。审查前先读 `.ael/system.k` 与相关 `verify-skill-manager/features/` 配方。

## 优先级

### P1：阻断合入

- 破坏 `.agents/skills/` 外部符号链接或本地实体目录。
- 配置或缓存数据损坏、丢失，或写入越过缓存边界。
- 违背双作用域冲突拒绝或缓存写边界不变量。
- 主路径崩溃、panic 或退出码契约错乱。

### P2：应修再合

- TOON / Human TTY / Skill Board 输出或行为不一致。
- 错误边界遗漏，或修复未覆盖目标场景。
- CLI 行为变化漏更 `GLOSSARY.md`、`.ael/system.k` 或 `verify-skill-manager/features/`。
- 人读文档（`README.md`、`LICENSE`）与代码/agent 文档混在同一 PR；`README.md` 必须单独开人读文档 PR 更新。

### Nit：可选

- 单次审查最多 3 条，仅限静默吞错、缺回归测试、高耦合难维护代码。

## 证据要求

- 每条发现必须给出 `file:line` 与具体输入或状态触发路径。
- 提出前先核对调用方与既有契约，排除误报。
- 修复建议需与当前架构边界一致。

## 禁报清单

- 命名风格偏好、排版与空行。
- `just check`、`scripts/repo-lint.py` 或 `ael check` 已拦截的机械问题。
- 未改动代码的既有问题。
- `src/version.blood` 等生成文件。
