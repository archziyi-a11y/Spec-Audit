# F-SKL-001 — OpenClaw Skill 最小包与 `audit_agent_qualifications`（openclaw_skill）

**真源**：`workspace/features.json`（F-SKL-001）、`workspace/decisions_log.md` **D-POV-011**、`workspace/contract_docs/openclaw_skill_surface.yaml`。  
**分发提示词**：`workspace/feature_unit_handoff/F-SKL-001.md`。

## 范围

- **仅** `src/specaudit/openclaw_skill/**`、`tests/openclaw_skill/**`。
- 交付 **可安装/可导入** 的 Skill 形态（以 OpenClaw 约定为准，POV 可用 **Python 包 + 入口函数** 占位），对外 **`audit_agent_qualifications`** 与 **`openclaw_skill_surface.yaml`** 一致。
- **不**在 Skill 内复制 **F-WEB-001** 已实现的 **zip→submission→ETL→Reasoning** 逻辑；应 **调用** `specaudit.etl`、`specaudit.reasoning` 的公共 API，或与 `specaudit.web` **抽取共享编排函数**（D-POV-011）。

## 响应语义（与契约一致）

- **`audit_result`** 与 **`skill_error` 互斥**（`exactly_one_of`），见 `openclaw_skill_surface.yaml` → `validation`。
- **业务结论**（含 `needs_manual_review`）走 **`audit_result`**；**请求不合法、宿主前置失败、材料不可读**等走 **`skill_error`**，结构 **`error_envelope.schema.json`**，码表 **`error_codes.yaml`**（典型：`SKL_INVALID_REQUEST`、`SKL_INTERNAL`、`ETL_PAYLOAD_UNREADABLE`）。

## 与 HTTP 层的关系

| 能力 | F-WEB-001（HTTP） | F-SKL-001（Skill） |
|------|-------------------|---------------------|
| 编排 ETL + Reasoning | `POST /v1/audit/qualifications`（multipart zip） | `audit_agent_qualifications(documents, …)`（surface 请求形） |
| 契约 | `openapi.yaml` | `openclaw_skill_surface.yaml` |

二者应 **共享同一套** `extract_qualification_bundle` / `audit_from_reasoning_input`（或封装层），避免双实现。

## 测试与验收

| 项 | 说明 |
|----|------|
| 集成测 | `tests/openclaw_skill/**`：至少 **样例 documents → audit_result** 主路径；失败路径覆盖 **skill_error**。 |
| 门禁 | 集成级 Topology：**非 block**（D-POV-004），须 **落证据** 与 `decision_reason`（D-POV-006）。 |
| Lint | `ruff` / `mypy`（若启用）与 `features.json` 一致。 |

## Integrator 命令（建议）

```bash
python -m pytest tests/openclaw_skill -q
ruff check src/specaudit/openclaw_skill tests/openclaw_skill
```

## 相关文件

- `workspace/contract_docs/openclaw_skill_surface.yaml`
- `workspace/contract_docs/audit_result_schema.json`、`error_envelope.schema.json`、`error_codes.yaml`
- `src/specaudit/web/`（编排参考，**非**本 Feature 拥有路径）

## 实现位置

- 入口：`specaudit.openclaw_skill.audit_agent_qualifications`（`src/specaudit/openclaw_skill/audit.py`）
- JSON 请求模型：`specaudit.openclaw_skill.skill_request`（与 `POST /v1/audit/qualifications` 的 JSON body 对齐，避免 `import specaudit.web` 加载 FastAPI app）

文末声明：本文件仅覆盖 **F-SKL-001**；合并与主文档整理由 Integrator 负责。
