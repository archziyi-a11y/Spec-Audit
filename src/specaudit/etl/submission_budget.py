"""F-ETL-010：单次 qualification_bundle 提取的包级模型调用预算。"""

from __future__ import annotations

from dataclasses import dataclass

MODEL_META_MAX_LEN = 80


def format_model_meta_warning(kind: str, model_id: str) -> str:
    """生成写入 extraction_record.warnings 的 model 摘要（无密钥）。"""
    mid = model_id.strip()
    if len(mid) > MODEL_META_MAX_LEN:
        mid = mid[: MODEL_META_MAX_LEN - 3] + "..."
    return f"etl_model_meta:{kind}={mid}"


@dataclass
class SubmissionCallBudget:
    """与 ``route_strategy.budgets`` 对齐；``None`` 上限表示不限制。"""

    max_classifier: int | None
    max_vlm: int | None
    classifier_used: int = 0
    vlm_used: int = 0

    def try_begin_classifier_call(self) -> bool:
        if self.max_classifier is None:
            return True
        if self.classifier_used >= self.max_classifier:
            return False
        self.classifier_used += 1
        return True

    def try_begin_vlm_call(self) -> bool:
        if self.max_vlm is None:
            return True
        if self.vlm_used >= self.max_vlm:
            return False
        self.vlm_used += 1
        return True
