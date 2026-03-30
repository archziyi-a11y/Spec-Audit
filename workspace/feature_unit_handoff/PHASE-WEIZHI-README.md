# 味之轩 ETL 全链路迭代 — Agent 分发索引

**计划书**：[`workspace/docs/味之轩ETL全链路验收与迭代计划.md`](../docs/味之轩ETL全链路验收与迭代计划.md)  
**登记**：`workspace/features.json`（**F-ETL-005～007**、**F-WEB-004**、**F-RSN-009**、**F-WEB-003**；另见 **F-RSN-010**《补全计划书》P0 门禁，**`status: todo`**）

## 依赖与并行

| 顺序建议 | Feature ID | 模块 | 里程碑 | handoff |
|----------|------------|------|--------|---------|
| 1 | **F-ETL-005** | etl | M1 大图/VLM 输入 | [F-ETL-005.md](F-ETL-005.md) |
| 2a | **F-ETL-006** | etl | M2 执照 | [F-ETL-006.md](F-ETL-006.md)（依赖 **F-ETL-005**） |
| 2b | **F-ETL-007** | etl | M4 Route（bundle） | [F-ETL-007.md](F-ETL-007.md)（可与 2a **并行**） |
| 2c | **F-WEB-004** | web | M4 zip 路径 hint | [F-WEB-004.md](F-WEB-004.md)（可与 2a/2b **并行**） |
| 3 | **F-RSN-009** | reasoning | M3 身份证 | [F-RSN-009.md](F-RSN-009.md)（依赖 **F-RSN-004、F-RSN-005**） |
| 4 | **F-WEB-003** | web | M5 HTTP 基线 | [F-WEB-003.md](F-WEB-003.md)（依赖 **F-WEB-001**；**建议** M1～M4 联调后再标 done） |

### 《补全计划书》P0 门禁（可与味之轩并行）

| Feature ID | 模块 | 真源 | handoff |
|------------|------|------|---------|
| **F-RSN-010** | reasoning | [P0门禁与规则分阶段实施计划.md](../docs/P0门禁与规则分阶段实施计划.md) | [F-RSN-010.md](F-RSN-010.md)（依赖 **F-RSN-003**） |

## Agent 提示词组合（Feature Unit）

1. 全文复制对应 **`F-*.md`** 为会话首条。
2. **`docs/api/FEATURE_UNIT_PROMPT.md`** → 替换 **`{{FEATURE_ID}}`**。
3. **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`** → **`[MODULE_ID]`** = `etl` / `reasoning` / `web`。

## by-feature 规格摘要

`docs/api/by-feature/F-ETL-005.md` … `F-WEB-003.md`（含 **F-WEB-004**）；**F-RSN-010**
