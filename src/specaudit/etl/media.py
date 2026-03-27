"""媒体解码：kind + bytes -> 栅格图像；并可在入多模态接口前做尺寸策略。"""

from __future__ import annotations

import io
import os

from PIL import Image, UnidentifiedImageError

from specaudit.etl.error_envelope import build_error_envelope

# error_codes.yaml
CODE_UNSUPPORTED = "ETL_UNSUPPORTED_MEDIA"
CODE_UNREADABLE = "ETL_PAYLOAD_UNREADABLE"


def _truthy(name: str, *, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _env_int(name: str, *, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        return int(raw.strip())
    except ValueError:
        return default


def _try_pdf_first_page_png(payload: bytes) -> bytes | None:
    """若已安装 pypdfium2，将 PDF 首页栅格化为 PNG；否则返回 None。"""
    try:
        import pypdfium2 as pdfium  # noqa: PLC0415
    except ImportError:
        return None
    try:
        pdf = pdfium.PdfDocument(io.BytesIO(payload))
        if len(pdf) < 1:
            return None
        page = pdf[0]
        pil_image = page.render(scale=2).to_pil()
        rgb = pil_image.convert("RGB")
        buf = io.BytesIO()
        rgb.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return None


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

    if kind == "pdf_page":
        pdf_png = _try_pdf_first_page_png(payload)
        if pdf_png is not None:
            return pdf_png, None

    try:
        with Image.open(io.BytesIO(payload)) as im:
            rgb = im.convert("RGB")
            buf = io.BytesIO()
            rgb.save(buf, format="PNG")
            return buf.getvalue(), None
    except UnidentifiedImageError:
        detail = "无法识别为有效图像（魔数/格式损坏"
        if kind == "pdf_page":
            detail += (
                "；若为 PDF 请安装可选依赖：pip install \"specaudit[vlm]\" "
                "或 pypdfium2 以栅格化首页"
            )
        detail += "）"
        return None, build_error_envelope(
            CODE_UNREADABLE,
            detail,
            {"kind": kind},
        )
    except OSError as exc:
        return None, build_error_envelope(
            CODE_UNREADABLE,
            "图像解码失败",
            {"kind": kind, "error": type(exc).__name__},
        )


def prepare_image_for_multimodal(
    raster_png: bytes,
) -> tuple[bytes, str, list[str]]:
    """
    将栅格 PNG 规整到多模态接口可接受范围（可配置）。

    环境变量（默认值）：
    - SPECAUDIT_MM_IMAGE_POLICY_ENABLED (true)
    - SPECAUDIT_MM_MAX_EDGE (2048)
    - SPECAUDIT_MM_MAX_BYTES (9500000)
    - SPECAUDIT_MM_JPEG_QUALITY_START (90)
    - SPECAUDIT_MM_JPEG_QUALITY_MIN (50)
    - SPECAUDIT_MM_JPEG_QUALITY_STEP (10)
    """
    if not _truthy("SPECAUDIT_MM_IMAGE_POLICY_ENABLED", default=True):
        return raster_png, "image/png", []

    max_edge = max(0, _env_int("SPECAUDIT_MM_MAX_EDGE", default=2048))
    max_bytes = max(0, _env_int("SPECAUDIT_MM_MAX_BYTES", default=9_500_000))
    quality_start = min(
        100, max(1, _env_int("SPECAUDIT_MM_JPEG_QUALITY_START", default=90))
    )
    quality_min = min(
        100, max(1, _env_int("SPECAUDIT_MM_JPEG_QUALITY_MIN", default=50))
    )
    quality_step = max(1, _env_int("SPECAUDIT_MM_JPEG_QUALITY_STEP", default=10))

    if quality_start < quality_min:
        quality_start, quality_min = quality_min, quality_start

    warnings: list[str] = []
    try:
        with Image.open(io.BytesIO(raster_png)) as im:
            rgb = im.convert("RGB")
            if max_edge > 0:
                w, h = rgb.size
                longest = max(w, h)
                if longest > max_edge:
                    scale = max_edge / float(longest)
                    nw = max(1, int(w * scale))
                    nh = max(1, int(h * scale))
                    rgb = rgb.resize((nw, nh), Image.Resampling.LANCZOS)
                    warnings.append(f"mm_resized:{w}x{h}->{nw}x{nh}")

            png_buf = io.BytesIO()
            rgb.save(png_buf, format="PNG")
            png_bytes = png_buf.getvalue()
            if max_bytes <= 0 or len(png_bytes) <= max_bytes:
                if max_bytes > 0 and len(raster_png) > len(png_bytes):
                    warnings.append("mm_png_reencoded")
                return png_bytes, "image/png", warnings

            best_jpeg = b""
            best_quality = quality_min
            for quality in range(quality_start, quality_min - 1, -quality_step):
                jpg_buf = io.BytesIO()
                rgb.save(
                    jpg_buf,
                    format="JPEG",
                    quality=quality,
                    optimize=True,
                )
                cand = jpg_buf.getvalue()
                if not best_jpeg or len(cand) < len(best_jpeg):
                    best_jpeg = cand
                    best_quality = quality
                if len(cand) <= max_bytes:
                    warnings.append(f"mm_transcoded_jpeg:q{quality}")
                    return cand, "image/jpeg", warnings

            if best_jpeg:
                warnings.append(f"mm_transcoded_jpeg:q{best_quality}")
                warnings.append("mm_limit_not_met")
                return best_jpeg, "image/jpeg", warnings
    except OSError:
        # 栅格策略失败不应阻断抽取，回退到原 PNG
        return raster_png, "image/png", ["mm_policy_fallback_original"]

    return raster_png, "image/png", warnings
