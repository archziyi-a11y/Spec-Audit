"""pytest 全局钩子：硅基流动等真机用例默认跳过。"""

from __future__ import annotations

import pytest


def pytest_collection_modifyitems(
    config: pytest.Config,
    items: list[pytest.Item],
) -> None:
    markexpr = (config.getoption("markexpr", default="") or "").strip()
    compact = markexpr.replace(" ", "")
    if markexpr and "siliconflow" in markexpr and "notsiliconflow" not in compact:
        return

    skip_sf = pytest.mark.skip(
        reason="真机用例：仅在使用 pytest -m siliconflow 时运行（须配置有效环境变量）",
    )
    for item in items:
        if item.get_closest_marker("siliconflow"):
            item.add_marker(skip_sf)
