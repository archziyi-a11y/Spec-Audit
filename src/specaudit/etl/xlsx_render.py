from __future__ import annotations

import io
from typing import Any

from PIL import Image, ImageDraw


def render_xlsx_like_table_png(
    grid: list[list[str]],
    *,
    title: str | None = None,
    cell_w: int = 260,
    cell_h: int = 32,
    max_cols: int = 8,
    max_rows: int = 28,
) -> bytes:
    """
    将二维字符串网格渲染为简单 PNG，用于 VLM 兜底识别。

    说明：仅为兜底路径的轻量渲染（不追求 Excel 还原）。
    """
    rows = grid[:max_rows]
    rows = [r[:max_cols] for r in rows]
    n_rows = max(1, len(rows))
    n_cols = max(1, max((len(r) for r in rows), default=1))

    header_h = 44 if title else 18
    w = max(640, n_cols * cell_w + 40)
    h = header_h + n_rows * cell_h + 40

    im = Image.new("RGB", (w, h), (250, 250, 250))
    draw = ImageDraw.Draw(im)

    if title:
        draw.rectangle([0, 0, w, header_h], fill=(245, 245, 245))
        draw.text((20, 12), title[:120], fill=(20, 20, 20))

    x0 = 20
    y0 = header_h
    for r in range(n_rows):
        for c in range(n_cols):
            x1 = x0 + c * cell_w
            y1 = y0 + r * cell_h
            x2 = x1 + cell_w
            y2 = y1 + cell_h
            draw.rectangle([x1, y1, x2, y2], outline=(200, 200, 200), width=1)
            txt = ""
            if r < len(rows) and c < len(rows[r]):
                txt = rows[r][c] or ""
            txt = txt.replace("\n", " ").strip()
            if len(txt) > 44:
                txt = txt[:41] + "..."
            draw.text((x1 + 8, y1 + 8), txt, fill=(30, 30, 30))

    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def values_to_grid(
    values: list[list[Any]], *, max_rows: int = 60, max_cols: int = 12
) -> list[list[str]]:
    grid: list[list[str]] = []
    for r in values[:max_rows]:
        row: list[str] = []
        for v in r[:max_cols]:
            if v is None:
                row.append("")
            else:
                row.append(str(v))
        grid.append(row)
    return grid

