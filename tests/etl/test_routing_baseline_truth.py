"""F-ETL-013 M0：路由真值表与 zip_import 路径启发式对齐（可 CI 复跑，零外呼）。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from specaudit.web.zip_import import _guess_document_type_hint

_REPO_ROOT = Path(__file__).resolve().parents[2]
_PACKAGES_DIR = _REPO_ROOT / "workspace" / "data" / "routing-baseline" / "packages"


def _load_package_files() -> list[Path]:
    return sorted(_PACKAGES_DIR.glob("golden-*-m0.json"))


@pytest.mark.parametrize(
    "package_path",
    _load_package_files(),
    ids=lambda p: p.stem,
)
def test_routing_truth_table_matches_zip_import_hint(package_path: Path) -> None:
    data = json.loads(package_path.read_text(encoding="utf-8"))
    package_id = data["package_id"]
    for row in data["rows"]:
        path = row["path"]
        expected = row["expected_document_type_hint"]
        got = _guess_document_type_hint(path)
        assert got == expected, (
            f"{package_id} path={path!r}: expected hint {expected!r}, got {got!r}"
        )


def test_at_least_three_golden_packages() -> None:
    files = _load_package_files()
    assert len(files) >= 3, f"expected >=3 golden-*-m0.json under {_PACKAGES_DIR}"
