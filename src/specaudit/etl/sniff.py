"""魔数嗅探：声明的 kind 与 payload 字节不一致时以嗅探结果为准，并记录告警。"""

from __future__ import annotations

# 与 qualification_submission.kind 对齐的粗粒度分类
SNIFF_IMAGE = "image"
SNIFF_PDF = "pdf"
SNIFF_XLSX = "xlsx"
SNIFF_UNKNOWN = "unknown"


def sniff_media_kind(payload: bytes) -> str:
    """返回与解码路径相关的格式类别（不解析整文件）。"""
    if not payload:
        return SNIFF_UNKNOWN
    if len(payload) >= 8 and payload[:8] == b"\x89PNG\r\n\x1a\n":
        return SNIFF_IMAGE
    if len(payload) >= 3 and payload[:3] == b"\xff\xd8\xff":
        return SNIFF_IMAGE
    if len(payload) >= 6 and payload[:6] in (b"GIF87a", b"GIF89a"):
        return SNIFF_IMAGE
    if len(payload) >= 4 and payload[:4] == b"%PDF":
        return SNIFF_PDF
    if len(payload) >= 4 and payload[:2] == b"PK":
        # OOXML / zip；POV 将 xlsx 与材料包中表格类 zip 统一视为 xlsx 路径
        return SNIFF_XLSX
    return SNIFF_UNKNOWN


def sniff_to_submission_kind(sniff: str) -> str:
    """将嗅探类别映射为 submission.files[].kind 使用的枚举值。"""
    if sniff == SNIFF_IMAGE:
        return "image"
    if sniff == SNIFF_PDF:
        return "pdf_page"
    if sniff == SNIFF_XLSX:
        return "xlsx"
    return "other"


def effective_kind_for_vlm(declared_kind: str, payload: bytes) -> tuple[str, list[str]]:
    """
    计算用于 rasterize / extract 的有效 kind。

    若魔数可识别且与声明不一致，采用嗅探结果并写入告警（对齐《计划书》§3.2 类型嗅探）。
    """
    sniff = sniff_media_kind(payload)
    sniff_kind = sniff_to_submission_kind(sniff)
    warnings: list[str] = []

    if sniff == SNIFF_UNKNOWN:
        return declared_kind, warnings

    if sniff_kind != declared_kind:
        warnings.append(
            "kind_mismatch: declared_kind="
            f"{declared_kind!r}, sniffed_kind={sniff_kind!r} (magic preferred)"
        )
    return sniff_kind, warnings
