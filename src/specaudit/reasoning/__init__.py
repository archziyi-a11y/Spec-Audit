"""Reasoning：无状态规则审核，输出 audit_result_schema。

对外主入口：`audit_from_reasoning_input` — 输入为符合 `reasoning_input.schema.json`
一分支的 dict，输出为可 JSON 序列化的 `audit_result` dict。

- **verdict**：`pass` | `fail` | `needs_manual_review`，与
  `audit_result_schema` 枚举一致。
- **structured_license**：校验统一社会信用代码、文档类型、营业期限（相对
  `optional_context.audit_as_of_date`，缺省用 `checked_at` 的 UTC 日历日）。
- **etl_error**：将 ETL `error_envelope` 映射为可展示的 `hard_missing` /
  `rule_violations`，不伪造业务字段（见 `qualification-pipeline.yaml` error_policy）。
- **qualification_bundle**：F-RSN-001 为 stub，返回 `needs_manual_review`。

不调用 VLM；不解析 OpenClaw 请求信封。
"""

from specaudit.reasoning.audit import audit_from_reasoning_input

__all__ = ["audit_from_reasoning_input"]
