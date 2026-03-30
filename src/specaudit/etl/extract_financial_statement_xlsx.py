from __future__ import annotations

import io
import os
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from specaudit.etl.error_envelope import build_error_envelope
from specaudit.etl.xlsx_render import render_xlsx_like_table_png, values_to_grid

# error_codes.yaml
CODE_EXTRACT_FAILED = "ETL_EXTRACT_FAILED"

if TYPE_CHECKING:
    from specaudit.etl.submission_budget import SubmissionCallBudget


@dataclass(frozen=True)
class FinancialStatementXlsxParse:
    structured: dict[str, Any]
    confidence: float
    warnings: list[str]


_RE_YEAR = re.compile(r"(20\d{2})\s*年")
_RE_BUCKET_PRIOR = re.compile(r"(年度|年报|年\s*度)")
_RE_BUCKET_RECENT = re.compile(r"(季度|月度|月报|本月|本季|截至|期末)")


def _truthy(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def _normalize_text(s: str) -> str:
    return s.replace("\u3000", " ").replace("\t", " ").strip()


def _detect_statement_kind(text: str) -> str | None:
    t = text
    if any(k in t for k in ("资产负债表", "资产负债")):
        return "balance_sheet"
    if any(k in t for k in ("利润表", "损益表", "收益表")):
        return "income_statement"
    return None


def _detect_period_bucket(text: str) -> str | None:
    t = text
    if _RE_BUCKET_PRIOR.search(t):
        return "prior_year"
    if _RE_BUCKET_RECENT.search(t):
        return "recent"
    return None


def _extract_entity_name_from_grid(grid: list[list[str]]) -> str | None:
    keys = ("单位名称", "编制单位", "公司名称", "企业名称", "名称")
    for r in range(len(grid)):
        for c in range(len(grid[r])):
            v = _normalize_text(grid[r][c])
            if not v:
                continue
            if any(
                v == k or v.startswith(k + "：") or v.startswith(k + ":") for k in keys
            ):
                # 同格冒号
                for k in keys:
                    if v.startswith(k + "：") or v.startswith(k + ":"):
                        cand = _normalize_text(v.split("：", 1)[-1].split(":", 1)[-1])
                        if cand:
                            return cand
                # 右侧单元格
                if c + 1 < len(grid[r]):
                    cand = _normalize_text(grid[r][c + 1])
                    if cand:
                        return cand
                # 下一行同列
                if r + 1 < len(grid) and c < len(grid[r + 1]):
                    cand = _normalize_text(grid[r + 1][c])
                    if cand:
                        return cand
    return None


def _extract_period_text_from_grid(grid: list[list[str]]) -> str | None:
    keys = ("期间", "报告期", "会计期间", "所属期", "报表期间", "截止日期")
    for r in range(len(grid)):
        for c in range(len(grid[r])):
            v = _normalize_text(grid[r][c])
            if not v:
                continue
            if any(
                v == k or v.startswith(k + "：") or v.startswith(k + ":") for k in keys
            ):
                for k in keys:
                    if v.startswith(k + "：") or v.startswith(k + ":"):
                        cand = _normalize_text(v.split("：", 1)[-1].split(":", 1)[-1])
                        if cand:
                            return cand
                if c + 1 < len(grid[r]):
                    cand = _normalize_text(grid[r][c + 1])
                    if cand:
                        return cand
    return None


def _read_first_sheet_values(
    payload: bytes, *, max_rows: int = 60, max_cols: int = 12
) -> tuple[str, list[list[Any]]]:
    try:
        from openpyxl import load_workbook  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("missing_openpyxl") from exc

    wb = load_workbook(io.BytesIO(payload), read_only=True, data_only=True)
    if not wb.sheetnames:
        return "Sheet1", []
    ws = wb[wb.sheetnames[0]]
    values: list[list[Any]] = []
    for r_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        if r_idx > max_rows:
            break
        values.append(list(row[:max_cols]))
    return ws.title, values


def parse_financial_statement_xlsx(
    payload: bytes,
    *,
    source_hint: str | None = None,
    vlm: Any | None = None,
    vlm_budget: SubmissionCallBudget | None = None,
) -> FinancialStatementXlsxParse | dict[str, Any]:
    """
    F-ETL-004：financial_statement + kind=xlsx 的结构化解析。

    返回：
    - 成功：FinancialStatementXlsxParse（含 structured / confidence / warnings）
    - 失败：error_envelope（供上层包装为 structured.etl_error）
    """
    warnings: list[str] = []
    try:
        sheet_title, values = _read_first_sheet_values(payload)
    except RuntimeError as exc:
        if str(exc) == "missing_openpyxl":
            return build_error_envelope(
                CODE_EXTRACT_FAILED,
                "缺少 xlsx 解析依赖 openpyxl",
                {"missing_dependency": "openpyxl"},
            )
        return build_error_envelope(
            CODE_EXTRACT_FAILED,
            "xlsx 解析失败",
            {"detail": str(exc)},
        )
    except Exception as exc:  # noqa: BLE001
        return build_error_envelope(
            CODE_EXTRACT_FAILED,
            "xlsx 解析失败",
            {"exception_type": type(exc).__name__},
        )

    grid = values_to_grid(values)
    joined = " ".join(_normalize_text(x) for row in grid for x in row if x).strip()
    joined_with_title = f"{sheet_title} {joined}".strip()

    entity_name = _extract_entity_name_from_grid(grid)
    period_text = _extract_period_text_from_grid(grid)

    stmt_kind = _detect_statement_kind(joined_with_title)
    bucket = _detect_period_bucket((period_text or "") + " " + joined_with_title)

    # 文件名线索
    if source_hint:
        y = _RE_YEAR.search(source_hint)
        if y:
            warnings.append("period_anchor:source_hint_year")
        if stmt_kind is None:
            stmt_kind = _detect_statement_kind(source_hint)
        if bucket is None:
            bucket = _detect_period_bucket(source_hint)

    conf = 0.35
    if entity_name:
        conf += 0.25
    if stmt_kind:
        conf += 0.2
    if bucket or period_text:
        conf += 0.2
    conf = float(min(0.95, max(0.05, conf)))

    structured: dict[str, Any] = {
        "entity_name": entity_name or "",
        "statement_kind": stmt_kind or "balance_sheet",
        "period_bucket": bucket or "recent",
        "extraction_confidence": conf,
        "source_kind": "xlsx",
        "xlsx_anchor": {
            "sheet_title": sheet_title,
            "period_text": period_text or "",
        },
    }

    # 低置信/失败兜底：渲图 + VLM（可配置）
    if conf < 0.6 and _truthy("SPECAUDIT_XLSX_VLM_FALLBACK_ENABLED"):
        extract_fn = getattr(vlm, "extract_document_structured", None)
        if callable(extract_fn):
            from specaudit.etl.vlm import StubVlmExtractor

            skip_vlm = False
            if (
                vlm is not None
                and not isinstance(vlm, StubVlmExtractor)
                and vlm_budget is not None
                and not vlm_budget.try_begin_vlm_call()
            ):
                warnings.append("route_budget_exhausted:vlm")
                skip_vlm = True
            if not skip_vlm:
                title = f"{source_hint or ''} / {sheet_title}"
                png = render_xlsx_like_table_png(grid, title=title)
                try:
                    vlm_struct = extract_fn(
                        "financial_statement", png, mime="image/png"
                    )
                    if isinstance(vlm_struct, dict) and vlm_struct:
                        warnings.append("xlsx_fallback:vlm_used")
                        ec_raw = vlm_struct.get("extraction_confidence", 0.4) or 0.4
                        return FinancialStatementXlsxParse(
                            structured=vlm_struct,
                            confidence=float(ec_raw),
                            warnings=warnings,
                        )
                except Exception as exc:  # noqa: BLE001
                    warnings.append(f"xlsx_fallback:vlm_failed:{type(exc).__name__}")

    return FinancialStatementXlsxParse(
        structured=structured,
        confidence=conf,
        warnings=warnings,
    )

