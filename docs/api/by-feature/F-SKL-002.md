# F-SKL-002 — 材料包构建、`qualification_submission` 与 skill_error（openclaw_skill）

**真源**：`workspace/features.json`（F-SKL-002）、`workspace/docs/计划书.md` §3.1 / §3.3、`workspace/docs/补全计划书.md` 阶段 A、**D-POV-011**。  
**分发提示词**：`workspace/feature_unit_handoff/F-SKL-002.md`。

## 范围

- **仅** `src/specaudit/openclaw_skill/**`、`tests/openclaw_skill/**`（可与 F-SKL-001 共享模块边界）。
- 实现 **宿主/目录 → `qualification_submission`** 的构建逻辑，满足 **`qualification_submission.schema.json`**。
- **与当前 ETL 兼容**：`files[].kind`、`document_type_hint`、payload 解析结果须能被 **`extract_qualification_bundle`** 消费（含 **F-ETL-003** 路由、**F-ETL-004** `financial_statement`+xlsx 等）。

## 错误路径（与全仓一致）

| 场景 | 期望 |
|------|------|
| `.WeDrive` / 外链占位、**无法解析为字节** | 宿主或 Skill 前置返回 **`skill_error`**，或进入 ETL 后 **`ETL_PAYLOAD_UNREADABLE`**（与 **`error_codes.yaml`** 一致） |
| **空 `files`**、非法 schema | **`skill_error`**（如 `SKL_INVALID_REQUEST`），**不**伪造 `audit_result` |

**禁止**：静默跳过文件导致 **假通过**；与 `qualification-pipeline.yaml` / Reasoning 输入契约对齐。

## 集成测试（DoD）

- **WeDrive 占位** / **不可解析 payload_ref** / **空 files** 等负例。
- **材料包主路径**：目录或 zip 解压后构建 submission → 调 ETL bundle →（可选）Reasoning，与 **F-WEB-001** 行为 **语义一致**（同一 `submission` 应得等价 bundle 结果，除环境密钥导致的抽取差异）。

## 与 F-SKL-001 的协作

- 若 **submission 构建** 与 **审核入口** 同包，可先 **抽取共用模块**（如 `submission_from_directory`）再分别被 Skill 入口与测试调用。
- **合并顺序**由 Integrator 定；建议 **先合入共享构建逻辑** 再扩测试。

## 文档交付

- Skill 包 **README**（或 `docs/` 片段）：**材料包目录约定**、**skill_error 码 ↔ 场景** 对照表。
- 本文 **`docs/api/by-feature/F-SKL-002.md`** 为 API/集成侧摘要。

## 相关契约

- `workspace/contract_docs/qualification_submission.schema.json`
- `workspace/contract_docs/error_codes.yaml`、`error_envelope.schema.json`
- `workspace/contract_docs/openclaw_skill_surface.yaml`

## 实现与测试（落地后）

- **代码**：`src/specaudit/openclaw_skill/submission_build.py`（`submission_from_directory`、`unpack_zip_to_submission`）、`errors.py`（`skill_error`）。
- **说明**：`unpack_zip_to_submission` 与 `specaudit.web.zip_import` 语义对齐；合并期可将 web 改为从本模块 re-export 以去重。
- **README**：`src/specaudit/openclaw_skill/README.md`（目录约定、skill_error 码表摘录）。
- **测试**：`tests/openclaw_skill/test_f_skl_002_submission.py`（WeDrive、不可解析 payload、空目录、`financial_statement`+xlsx、与 web 同 zip 对照）。

文末声明：本文件仅覆盖 **F-SKL-002**；合并由 Integrator 负责。
