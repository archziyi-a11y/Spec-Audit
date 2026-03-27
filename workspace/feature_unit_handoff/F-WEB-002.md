# F-WEB-002 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-WEB-002`**，模块 **`web`**。

## 硬约束

- 只在 `workspace/context_map.json` 中 **web** 的 `owned_paths` 内改动：`src/specaudit/web/**`、`tests/web/**`
- 契约/API 文档同步见 `features.json` 本条
- `docs/api/by-feature/F-WEB-002.md`；模块级 Topology Gate

## 任务

落实 **`workspace/docs/补全计划书.md` §5 阶段 D** 与 **§6 验收清单**中与 **HTTP 编排、集成测试、稳定性** 相关的 **web 层** 部分：

1. **味之轩材料** 金标准：在固定 `optional_context` 下，经 **zip → submission → ETL → Reasoning** 的 **自动化回归** 路径可重复执行（测试或脚本位置由实现选定，须写入 `docs/api/by-feature/F-WEB-002.md`）。
2. 与 **`docs/api/openapi.yaml`** 一致；不替代 **F-SKL-*** 的 Skill 打包，但可为 Integrator 提供 **可引用** 的端到端命令与期望。
3. **不**在本条实现 **openclaw_skill** 目录内业务逻辑（属 F-SKL-001/002）；仅 **编排调用** 已有库接口。

## 必读

1. `workspace/features.json` → **F-WEB-002**
2. `workspace/docs/补全计划书.md` §5 阶段 D、§6
3. `docs/api/FASTAPI_IMPLEMENTATION_PLAN.md`（若存在）
4. `tests/web/**` 现有夹具

## 依赖

- **F-WEB-001** 已 done；依赖 ETL/Reasoning 相关增量 **可联调** 后再标 done。

## 文档

- `{{FEATURE_ID}}` = **F-WEB-002** → `docs/api/by-feature/F-WEB-002.md`

## 交付报告

（同 F-ETL-003 模板，Feature ID 改为 F-WEB-002）
