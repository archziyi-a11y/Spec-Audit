"""F-ETL-010 M1：硅基流动真机烟测（默认跳过，见 tests/conftest.py）。"""

from __future__ import annotations

import os

import pytest

from specaudit.etl.classifier_factory import build_document_classifier_from_env
from specaudit.etl.vlm_factory import build_vlm_extractor_from_env


@pytest.mark.siliconflow
def test_build_vlm_extractor_live_env() -> None:
    """需 SPECAUDIT_VLM_ENABLED=1 与有效 Key；未配置时可能抛 ValueError。"""
    if not os.environ.get("SPECAUDIT_VLM_ENABLED", "").strip():
        pytest.skip("未设置 SPECAUDIT_VLM_ENABLED")
    client = build_vlm_extractor_from_env()
    from specaudit.etl.vlm import StubVlmExtractor

    assert not isinstance(client, StubVlmExtractor)


@pytest.mark.siliconflow
def test_build_classifier_live_env() -> None:
    if not os.environ.get("SPECAUDIT_CLASSIFIER_ENABLED", "").strip():
        pytest.skip("未设置 SPECAUDIT_CLASSIFIER_ENABLED")
    clf = build_document_classifier_from_env()
    from specaudit.etl.classifier import StubDocumentClassifier

    assert not isinstance(clf, StubDocumentClassifier)
