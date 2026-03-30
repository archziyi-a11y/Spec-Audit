"""阿里云 ocr-api → ETL / Reasoning 字段（需 alibabacloud-ocr-api20210707）。"""

from __future__ import annotations

import json
import os
import re
from io import BytesIO
from typing import Any

from specaudit.etl.validate_license import (
    BusinessLicenseValidationError,
    validate_business_license,
)


def _aliyun_structured_cache_namespace(endpoint: str) -> str:
    """进程内 OCR 缓存命名空间：换地域/SDK 语义时可与旧缓存隔离。"""
    bump = os.environ.get("SPECAUDIT_ALIYUN_OCR_CACHE_BUMP", "").strip()
    base = f"aliyun:ocr-api20210707:{endpoint}"
    if bump:
        return f"{base}:bump={bump}"
    return base


def _coalesce_valid_period_from_inner(inner: dict[str, Any]) -> str:
    """
    阿里云 RecognizeBusinessLicense 各版本字段名差异较大；尽量拼出营业期限原文，
    再由 bundle 侧 ``finalize_business_license_structured`` 与 Reasoning 对齐
    （F-ETL-008）。
    """
    keys = (
        "validPeriod",
        "ValidPeriod",
        "validToDate",
        "ValidToDate",
        "businessTerm",
        "BusinessTerm",
        "operationPeriod",
        "OperationPeriod",
        "validDateTo",
        "ValidDateTo",
        "endDate",
        "EndDate",
    )
    for k in keys:
        v = inner.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    for block_key in ("businessLicenseInfo", "licenseInfo", "result", "data"):
        block = inner.get(block_key)
        if not isinstance(block, dict):
            continue
        for k in keys:
            v = block.get(k)
            if isinstance(v, str) and v.strip():
                return v.strip()
    vfrom = inner.get("validFromDate") or inner.get("ValidFromDate") or ""
    vto = inner.get("validToDate") or inner.get("ValidToDate") or ""
    if (
        isinstance(vfrom, str)
        and isinstance(vto, str)
        and vfrom.strip()
        and vto.strip()
    ):
        return f"{vfrom.strip()}至{vto.strip()}"
    return ""


def _parse_business_license_data(raw_json: str) -> dict[str, Any] | None:
    try:
        outer = json.loads(raw_json)
    except json.JSONDecodeError:
        return None
    inner = outer.get("data")
    if not isinstance(inner, dict):
        return None

    uscc = inner.get("creditCode") or inner.get("CreditCode")
    legal_name = inner.get("companyName") or inner.get("CompanyName")
    legal_rep = inner.get("legalPerson") or inner.get("LegalPerson")
    scope = inner.get("businessScope") or inner.get("BusinessScope")
    addr = inner.get("businessAddress") or inner.get("BusinessAddress")
    capital = inner.get("registeredCapital") or inner.get("RegisteredCapital")
    valid_period = _coalesce_valid_period_from_inner(inner)

    est_raw = (
        inner.get("validFromDate")
        or inner.get("RegistrationDate")
        or inner.get("establishmentDate")
        or ""
    )
    establishment_date = _coerce_iso_date(str(est_raw))

    out: dict[str, Any] = {
        "document_type": "business_license",
        "extraction_confidence": 0.95,
    }
    if isinstance(uscc, str) and uscc.strip():
        out["unified_social_credit_code"] = uscc.strip()
    if isinstance(legal_name, str) and legal_name.strip():
        out["legal_name"] = legal_name.strip()
    if isinstance(legal_rep, str) and legal_rep.strip():
        out["legal_representative"] = legal_rep.strip()
    if isinstance(capital, str) and capital.strip():
        out["registered_capital"] = capital.strip()
    if isinstance(addr, str) and addr.strip():
        out["business_address"] = addr.strip()
    if isinstance(scope, str) and scope.strip():
        out["business_scope"] = scope.strip()
    if isinstance(valid_period, str) and valid_period.strip():
        out["valid_until"] = valid_period.strip()
    if establishment_date:
        out["establishment_date"] = establishment_date

    try:
        validate_business_license(out)
    except BusinessLicenseValidationError:
        return None
    return out


def _coerce_iso_date(s: str) -> str | None:
    s = s.strip()
    m = re.match(r"^(\d{4})(\d{2})(\d{2})$", s)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m2 = re.match(r"^(\d{4})年(\d{1,2})月(\d{1,2})日", s)
    if m2:
        y, mo, d = int(m2.group(1)), int(m2.group(2)), int(m2.group(3))
        return f"{y:04d}-{mo:02d}-{d:02d}"
    if len(s) >= 10 and s[4] == "-" and s[7] == "-":
        return s[:10]
    return None


def _parse_idcard_data(raw_json: str) -> dict[str, Any] | None:
    try:
        outer = json.loads(raw_json)
    except json.JSONDecodeError:
        return None
    data = outer.get("data")
    if not isinstance(data, dict):
        return None
    face = data.get("face")
    back = data.get("back")
    id_until = ""

    back_data: Any | None = None
    if isinstance(back, dict):
        back_data = back.get("data")
    if isinstance(back_data, dict):
        id_until = str(back_data.get("validPeriod") or "").strip()

    face_data: Any | None = None
    if not id_until and isinstance(face, dict):
        face_data = face.get("data")
    if not id_until and isinstance(face_data, dict):
        id_until = str(face_data.get("validPeriod") or "").strip()

    return {
        "extraction_confidence": 0.93,
        "has_front": isinstance(face, dict) and face.get("data") is not None,
        "has_back": isinstance(back, dict) and back.get("data") is not None,
        "id_valid_until": id_until or "",
    }


def _parse_estate_data(raw_json: str) -> dict[str, Any] | None:
    try:
        outer = json.loads(raw_json)
    except json.JSONDecodeError:
        return None
    data = outer.get("data")
    if not isinstance(data, dict):
        return None
    inner_any = data.get("data")
    inner: dict[str, Any] = inner_any if isinstance(inner_any, dict) else data

    owner = (
        inner.get("obligee")
        or inner.get("权利人")
        or inner.get("rightsHolder")
        or inner.get("ownerName")
        or ""
    )
    if isinstance(owner, dict):
        owner = owner.get("value") or ""
    vu = (
        inner.get("useLife")
        or inner.get("使用期限")
        or inner.get("validPeriod")
        or inner.get("权利期限")
        or ""
    )
    if isinstance(vu, dict):
        vu = vu.get("value") or ""

    return {
        "extraction_confidence": 0.9,
        "owner_name": str(owner).strip() if owner else "",
        "valid_until": str(vu).strip() if vu else "",
    }


class AliyunStructuredOcrClient:
    """RecognizeBusinessLicense / Idcard / EstateCertification。"""

    def __init__(
        self,
        *,
        access_key_id: str,
        access_key_secret: str,
        endpoint: str,
    ) -> None:
        from alibabacloud_ocr_api20210707.client import Client
        from alibabacloud_tea_openapi.models import Config

        self._endpoint = endpoint
        self._client = Client(
            Config(
                access_key_id=access_key_id,
                access_key_secret=access_key_secret,
                endpoint=endpoint,
            )
        )

    def ocr_cache_namespace(self) -> str:
        """与 ``ocr_cache`` 对齐：provider + API 版本 + endpoint；可选 bump 见 env。"""
        return _aliyun_structured_cache_namespace(self._endpoint)

    @classmethod
    def try_from_env(cls) -> AliyunStructuredOcrClient | None:
        """在 ``SPECAUDIT_ALIYUN_OCR_ENABLED`` 开启时由 factory 调用。"""
        ak = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID")
        sk = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_SECRET")
        if not ak or not sk:
            return None
        try:
            import alibabacloud_ocr_api20210707  # noqa: F401
        except ImportError:
            return None
        ep = os.environ.get(
            "ALIBABA_CLOUD_OCR_ENDPOINT", "ocr-api.cn-hangzhou.aliyuncs.com"
        )
        return cls(access_key_id=ak, access_key_secret=sk, endpoint=ep)

    def extract_business_license(self, image_bytes: bytes) -> dict[str, Any] | None:
        from alibabacloud_ocr_api20210707.models import RecognizeBusinessLicenseRequest
        from alibabacloud_tea_util.models import RuntimeOptions

        try:
            resp = self._client.recognize_business_license_with_options(
                RecognizeBusinessLicenseRequest(body=BytesIO(image_bytes)),
                RuntimeOptions(),
            )
        except Exception:
            return None
        body = resp.body
        if body is None or body.code or not body.data:
            return None
        return _parse_business_license_data(body.data)

    def extract_id_card(self, image_bytes: bytes) -> dict[str, Any] | None:
        from alibabacloud_ocr_api20210707.models import RecognizeIdcardRequest
        from alibabacloud_tea_util.models import RuntimeOptions

        try:
            resp = self._client.recognize_idcard_with_options(
                RecognizeIdcardRequest(
                    body=BytesIO(image_bytes),
                    output_figure=False,
                    output_quality_info=False,
                ),
                RuntimeOptions(),
            )
        except Exception:
            return None
        body = resp.body
        if body is None or body.code or not body.data:
            return None
        return _parse_idcard_data(body.data)

    def extract_property_rights(self, image_bytes: bytes) -> dict[str, Any] | None:
        from alibabacloud_ocr_api20210707.models import (
            RecognizeEstateCertificationRequest,
        )
        from alibabacloud_tea_util.models import RuntimeOptions

        try:
            resp = self._client.recognize_estate_certification_with_options(
                RecognizeEstateCertificationRequest(body=BytesIO(image_bytes)),
                RuntimeOptions(),
            )
        except Exception:
            return None
        body = resp.body
        if body is None or body.code or not body.data:
            return None
        return _parse_estate_data(body.data)


class AliyunGeneralOcrClient:
    """阿里云通用 OCR（用于 Route 层 hint 获取）。

    POV 约束：
    - Route 层只需要“文本线索/关键字”，不直接替代 Extract 的结构化 Recognize*。
    - 若 SDK/调用模型未就绪：返回 None（Route 层可继续走视觉分类器或 unknown 回退）。
    """

    def __init__(
        self,
        *,
        access_key_id: str,
        access_key_secret: str,
        endpoint: str,
    ) -> None:
        from alibabacloud_ocr_api20210707.client import Client
        from alibabacloud_tea_openapi.models import Config

        self._endpoint = endpoint
        self._client = Client(
            Config(
                access_key_id=access_key_id,
                access_key_secret=access_key_secret,
                endpoint=endpoint,
            )
        )

    def ocr_cache_namespace(self) -> str:
        return _aliyun_structured_cache_namespace(self._endpoint)

    @classmethod
    def try_from_env(cls) -> "AliyunGeneralOcrClient | None":
        ak = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID")
        sk = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_SECRET")
        if not ak or not sk:
            return None
        # POV：同一套包可能同时覆盖结构化与通用 OCR；未安装则安全跳过
        try:
            import alibabacloud_ocr_api20210707  # noqa: F401
        except ImportError:
            return None

        ep = os.environ.get(
            "ALIBABA_CLOUD_OCR_ENDPOINT", "ocr-api.cn-hangzhou.aliyuncs.com"
        )
        return cls(access_key_id=ak, access_key_secret=sk, endpoint=ep)

    def extract_general_text(self, image_bytes: bytes) -> str | None:
        """
        返回通用 OCR 的识别文本（用于猜测 document_type_hint）。

        由于 SDK 具体请求/方法名可能随版本差异，
        本方法采用“多种候选调用方式”+“宽松解析”：
        - 失败/无字段：返回 None
        - 成功：返回字符串（可能为空白，需要上层再做关键词判断）
        """
        from alibabacloud_tea_util.models import RuntimeOptions

        # 1) 尝试不同请求/调用方法名（SDK 版本兼容）
        candidates: list[tuple[str, str]] = [
            ("RecognizeTextRequest", "recognize_text_with_options"),
            ("RecognizeGeneralTextRequest", "recognize_general_text_with_options"),
            ("RecognizeGeneralOcrRequest", "recognize_general_ocr_with_options"),
        ]

        try:
            from alibabacloud_ocr_api20210707 import models as _models  # type: ignore
        except Exception:
            return None

        for req_name, method_name in candidates:
            try:
                req_cls = getattr(_models, req_name, None)
                if req_cls is None:
                    continue
                req = req_cls(body=BytesIO(image_bytes))

                fn = getattr(self._client, method_name, None)
                if fn is None:
                    continue

                resp = fn(req, RuntimeOptions())
                body = getattr(resp, "body", None)
                if body is None or getattr(body, "code", None):
                    continue
            except Exception:
                continue

            # 2) 宽松解析 resp.body.data / content / text
            try:
                data = getattr(body, "data", None)
                if data is None:
                    continue

                if isinstance(data, str):
                    text = data
                elif isinstance(data, dict):
                    # 多数 SDK 会给出 content/text/result/...
                    text = (
                        data.get("content")
                        or data.get("text")
                        or data.get("result")
                        or data.get("data")
                        or ""
                    )
                    if isinstance(text, dict):
                        text = str(text)
                else:
                    text = str(data)

                text = str(text or "").strip()
                if text:
                    return text
            except Exception:
                continue

        return None
