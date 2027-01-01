# src 开发规范

本目录是 Blood v0.0.30 源码，组件依赖与分层边界以 `.ael/system.k` 为唯一真源。

## 分层边界

- Core 组件（`config`、`links`、`paths`、`results`、`scanner`、`sources`、`toon` 等）不得依赖 Surface 组件。
- Surface 组件（`main`、`commands`、`render`、`board`、`board_ui`）只负责入口、命令编排与输出呈现，不得复制 Core 业务规则。
- 新增或调整组件依赖时同步更新 `.ael/system.k` 与 `.ael/ael.pins`，并运行 `ael check --strict`。
- 跨层数据只通过 Core 暴露的类型与函数传递。

## 界面设计变量真源

- 终端语义色、SGR 常量与跨表面符号常量统一由 `src/style.blood` 定义；`render.blood` 与 `board_ui.blood` 不得裸写 ANSI 转义或重复实现显示宽度算法。
- 其他 Blood 源码禁止直接写 `\u{1b}[` 或硬编码 ANSI 色码；`*_tests.blood` 可显式断言转义序列。
- 输出变动须保持 TOON、Human TTY 与 Skill Board 三个表面一致，并回归 `NO_COLOR` 逐字节输出。

## 代码规范

- 零死代码：移除不再被调用的函数、类型与分支，`blood lint --dead` 不得有告警。
- 零吞错：错误必须映射到既有错误类型并通过退出码与输出契约暴露，禁止空 catch 或静默回退。
- 零兼容壳：不留别名、旧路径包装或过渡层，调用方一次性迁移到新接口。
- 禁止占位实现与未完成分支。
- `src/version.blood` 由 `scripts/gen-version.sh` 生成，日常提交不得手改；发版场景用 `ALLOW_VERSION_EDIT=1` 或发布工作流生成。

## 局部测试

- 快速编译与静态检查：`blood check --all-errors`。
- 局部测试：`blood test <target>`（例如 `blood test skill_manager.render`），不得仅凭全量测试替代目标用例。
- 全量入口：`just check`（含 `blood check --all-errors`、`blood lint`（含 `--dead`）、`blood test`、`python3 scripts/repo-lint.py` 与 `ael check --strict`）。
