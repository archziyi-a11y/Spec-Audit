#!/usr/bin/env python3
"""
启动 FastAPI（与 inspect_bundle_from_zip 相同方式加载 env.aliyun / env.volcengine）。

用法（仓库根）:
  python scripts/serve_web.py
  python scripts/serve_web.py --port 8000
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

_spec = importlib.util.spec_from_file_location(
    "local_env_loader",
    _ROOT / "scripts" / "local_env_loader.py",
)
assert _spec and _spec.loader
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
_mod.load_local_env_for_etl(_ROOT)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()

    import uvicorn

    uvicorn.run(
        "specaudit.web.app:app",
        host=args.host,
        port=args.port,
        reload=False,
    )


if __name__ == "__main__":
    main()
