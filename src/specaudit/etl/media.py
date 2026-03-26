"""媒体解码：kind + bytes -> 供 VLM 使用的栅格图像字节。"""

from __future__ import annotations

import io

from PIL import Image, UnidentifiedImageError

from specaudit.etl.error_envelope import build_error_envelope

# error_codes.yaml
CODE_UNSUPPORTED = "ETL_UNSUPPORTED_MEDIA"
CODE_UNREADABLE = "ETL_PAYLOAD_UNREADABLE"


def rasterize_for_vlm(kind: str, payload: bytes) -> tuple[bytes | None, dict | None]:
    """
    将 payload 转为 PNG 字节供 VLM 消费。
    成功返回 (png_bytes, None)；失败返回 (None, error_envelope)。
    """
    if kind not in ("image", "pdf_page"):
        return None, build_error_envelope(
            CODE_UNSUPPORTED,
            f"POV 单执照路径不支持 kind={kind!r}，请使用 image 或 pdf_page",
            {"kind": kind},
        )

    if not payload:
        return None, build_error_envelope(
            CODE_UNREADABLE,
            "空 payload",
            {"kind": kind},
        )

    try:
        with Image.open(io.BytesIO(payload)) as im:
            rgb = im.convert("RGB")
            buf = io.BytesIO()
            rgb.save(buf, format="PNG")
            return buf.getvalue(), None
    except UnidentifiedImageError:
        return None, build_error_envelope(
            CODE_UNREADABLE,
            "无法识别为有效图像（魔数/格式损坏或 pdf_page 尚未栅格化）",
            {"kind": kind},
        )
    except OSError as exc:
        return None, build_error_envelope(
            CODE_UNREADABLE,
            "图像解码失败",
            {"kind": kind, "error": type(exc).__name__},
        )
