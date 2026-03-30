"""F-ETL-012：云 OCR 进程内缓存键含 provider/版本/endpoint，避免混用。"""

from __future__ import annotations

from specaudit.etl.ocr_cache import (
    get_cached,
    make_cache_key,
    reset_ocr_cache,
    set_cached,
    sha256_hex,
)


def test_make_cache_key_differs_by_namespace() -> None:
    reset_ocr_cache()
    payload = b"same-payload"
    k1 = make_cache_key("stage_x", payload, namespace="a:v1:ep1")
    k2 = make_cache_key("stage_x", payload, namespace="a:v1:ep2")
    assert k1 != k2


def test_cache_isolated_per_namespace() -> None:
    reset_ocr_cache()
    payload = b"blob"
    stage = "structured_ocr_business_license"
    ns_a = "aliyun:ocr-api20210707:ocr-api.cn-hangzhou.aliyuncs.com"
    ns_b = "aliyun:ocr-api20210707:ocr-api.cn-shanghai.aliyuncs.com"

    set_cached(stage, payload, {"x": 1}, namespace=ns_a)
    set_cached(stage, payload, {"x": 2}, namespace=ns_b)

    hit_a, val_a = get_cached(stage, payload, namespace=ns_a)
    hit_b, val_b = get_cached(stage, payload, namespace=ns_b)
    assert hit_a and hit_b
    assert val_a == {"x": 1}
    assert val_b == {"x": 2}


def test_backward_compat_key_without_namespace() -> None:
    reset_ocr_cache()
    payload = b"z"
    stage = "route_generic_ocr_text"
    set_cached(stage, payload, "hello")
    hit, v = get_cached(stage, payload)
    assert hit and v == "hello"
    assert make_cache_key(stage, payload) == f"{stage}:{sha256_hex(payload)}"
