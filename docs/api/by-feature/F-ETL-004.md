## Feature：F-ETL-004（etl）— financial_statement + xlsx 结构化解析

### 目标

当 `qualification_submission.files[].document_type_hint == "financial_statement"` 且 `kind == "xlsx"`（或魔数嗅探为 xlsx）时，ETL 优先走 **openpyxl/pandas** 的结构化解析路径，产出 **可被契约校验** 的结构化字段；在解析失败或低置信时，支持 **可配置** 的“渲图 + VLM”混合兜底。

### 影响范围

- **实现**：`src/specaudit/etl/**`
- **测试**：`tests/etl/**`
- **契约基线**：
  - `workspace/contract_docs/extraction_record.schema.json`：`document_type` 已包含 `financial_statement`
  - `workspace/contract_docs/rule_catalog.yaml`：`document_type_catalog` 已包含 `financial_statement`
  - 当前 `financial_statement` 尚未绑定专项 schema（`schema: null`），因此 `structured` 允许扩展字段；但本 Feature 会固定一组“最小字段集”供 Reasoning 使用。

### 输入（submission 文件条目）

关键字段：

- `document_type_hint`: `"financial_statement"`
- `kind`: `"xlsx"`（若声明不一致，ETL 以魔数嗅探优先，见 `kind_mismatch` 告警）
- `source_hint`：可选，用于增强“期间/表种”推断（例如文件名含 `2023年度`、`资产负债表`）

### 输出（extraction_record.structured 最小字段集）

对 `document_type="financial_statement"`，ETL 结构化解析路径输出至少以下字段（与 `src/specaudit/etl/document_prompts.py` 的 VLM 字段命名对齐）：

- `entity_name`：报表主体名称（字符串；无法识别时为空字符串）
- `statement_kind`：`"balance_sheet"` 或 `"income_statement"`
- `period_bucket`：`"prior_year"`（上一年度）或 `"recent"`（最近一季/月）
- `extraction_confidence`：0~1（数字）

同时会包含一些辅助锚点字段（不保证稳定，供调试/可解释性）：

- `xlsx_anchor.sheet_title`
- `xlsx_anchor.period_text`

### 失败语义

若 xlsx 解析失败（不可读/依赖缺失/异常），该文件对应 extraction_record 输出为：

- `document_type="financial_statement"`
- `structured.etl_error` 为 `error_envelope`（`code` 通常为 `ETL_EXTRACT_FAILED`）

### 混合兜底（渲图 + VLM）

当结构化解析低置信（例如 `< 0.6`）且开启环境变量开关时，会将 xlsx 的前若干行列渲染成 PNG 并调用多文档 VLM 的 `financial_statement` 提示词进行兜底抽取：

- 开关：`SPECAUDIT_XLSX_VLM_FALLBACK_ENABLED=1`
- 行为：`warnings` 会包含 `xlsx_fallback:vlm_used`（或失败原因）

注意：该兜底涉及模型调用与计费，默认建议关闭，仅在需要时开启。

### 测试用例

- `tests/etl/test_financial_statement_xlsx.py`
  - 构造最小 xlsx（单位名称、期间、资产负债表关键字）
  - 断言最小字段集可用且 `period_bucket` 推断为 `prior_year`

---

文末声明：本文件仅覆盖 **F-ETL-004**；其他 Feature 的合并与主文档整理由 Integrator 负责。

