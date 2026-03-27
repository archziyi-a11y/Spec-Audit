# F-WEB-002 — 阶段 D：HTTP 编排稳定性与味之轩金标准（web）

**真源**：`workspace/docs/补全计划书.md` §5 阶段 D、§6；`workspace/feature_unit_handoff/F-WEB-002.md`。

## 范围

- **仅** FastAPI 编排层：`multipart` zip → `qualification_submission` → `extract_qualification_bundle` → `audit_from_reasoning_input`。
- **不**实现 OpenClaw Skill 包内业务（见 F-SKL-001/002）；契约以 `docs/api/openapi.yaml` 与 `workspace/contract_docs/` 为准。

## 固定 `optional_context`（金标准对齐）

与 `tests/reasoning/test_f_rsn_002.py` 味之轩用例一致，web 回归默认使用：

```json
{
  "audit_as_of_date": "2026-03-25",
  "four_flows_strictness": "strict"
}
```

`multipart` 请求中该对象须作为表单字段 **`optional_context`** 的 **JSON 字符串**（非结构化表单嵌套）。

## 自动化回归位置与行为

| 测试 | 文件 | 说明 |
|------|------|------|
| 稳定性（真实 ETL） | `tests/web/test_f_web_002_golden.py` → `test_multipart_fixed_optional_context_repeatable` | 使用 `tests/web/fixtures/sample-material-qualification.zip`，固定上表 `optional_context`，**连续两次** `POST /v1/audit/qualifications`；断言 `verdict`、`hard_missing`、**rule_violations 的 rule_id 多重集**一致（排除 `audit_id` / `checked_at` 等非确定性字段）。 |
| 味之轩等价 pass（ETL 打桩） | 同上 → `test_multipart_mizhi_fixture_bundle_passes_via_etl_stub` | 仍将请求走 **zip 解压与 submission 构建**；将 `extract_qualification_bundle` 替换为返回 `tests/reasoning/fixtures/qualification_bundle_mizhi_zuo_pass.json`，断言 HTTP 响应 **`verdict=pass`** 且两次结果在相同核心字段上一致。用于在**不依赖**完整 `workspace/data/味之轩材料` 云抽取的前提下，锁定 **HTTP + Reasoning** 金标准路径。 |

**说明**：第二条为 **编排层**金标准；**全量真实材料包**（`workspace/data/味之轩材料` 目录打 zip）需在具备与补全计划书一致的 ETL/密钥环境时由人工或 CI 另行执行，豁免须记 `decisions_log`。

## Integrator 可引用的命令

```bash
# web 范围（含 F-WEB-002）
python -m pytest tests/web -q

# 仅 F-WEB-002 新增用例
python -m pytest tests/web/test_f_web_002_golden.py -q
```

建议与仓库约定一致：`uv run pytest ...`。

## 与 FASTAPI 计划书的关系

目标 G1–G6 见 `docs/api/FASTAPI_IMPLEMENTATION_PLAN.md`；F-WEB-002 在其上增加 **阶段 D** 的**可重复性**与**味之轩等价 bundle** 的 HTTP 级断言。

## 相关契约

- `workspace/contract_docs/optional_context_schema.json`
- `docs/api/openapi.yaml`（`POST /v1/audit/qualifications`）
