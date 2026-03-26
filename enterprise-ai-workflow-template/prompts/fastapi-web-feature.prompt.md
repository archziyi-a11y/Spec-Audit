# FastAPI Web POV — Feature Unit Prompt（模板）

将本提示词与业务仓库中的 **`docs/api/FASTAPI_IMPLEMENTATION_PLAN.md`**、**`docs/api/FASTAPI_WEB_FEATURE_PROMPT.md`** 一并使用；后者为 **可分发的功能模块任务**（含 `{{FEATURE_ID}}`、DoD、门禁），前者为 **技术实施细则**。

## 与 Architect 输出对齐

| Architect 步骤 | 本任务中的落点 |
|----------------|----------------|
| 识别可隔离模块 | `specaudit.web`：HTTP、zip→submission、调用 ETL/Reasoning |
| 输入/输出边界 | 见业务仓库 `FASTAPI_WEB_FEATURE_PROMPT.md` §1 |
| 契约 | `openapi.yaml`、`contract_docs/`、`error_codes.yaml`；变更记 `decisions_log` |
| DoD 与质量门禁 | 见 `FASTAPI_WEB_FEATURE_PROMPT.md` §2–§3 |
| 门禁触发 | **模块级**：本 Feature Unit 交付前 |
| 分发 | 单 Agent + `F-WEB-001`（或项目约定 id） |

## 使用方式

1. 在业务仓库（如 SpecAudit）复制 **`docs/api/FASTAPI_WEB_FEATURE_PROMPT.md`** 全文，替换 **`{{FEATURE_ID}}`**。  
2. 将 **`docs/api/FASTAPI_IMPLEMENTATION_PLAN.md`** 作为附件或首读链接。  
3. 会话结束后按该文件 §5 输出交付报告。
