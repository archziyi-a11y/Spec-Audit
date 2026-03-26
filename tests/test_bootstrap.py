"""阶段二环境自检：包可导入、占位通过。"""

from specaudit import __version__


def test_package_version() -> None:
    assert __version__ == "0.1.0"
