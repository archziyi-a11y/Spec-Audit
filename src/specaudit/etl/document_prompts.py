"""多文档类型 VLM 抽取：用户提示词（输出须为单一 JSON 对象）。"""

from __future__ import annotations

# document_type -> 追加在通用系统提示后的专项说明
DOCUMENT_TYPE_SYSTEM_SUFFIX: dict[str, str] = {
    "id_card": (
        "文档类型：中国居民身份证。请判断本图是否包含人像面/国徽面（可多张拼在一张图里）。"
        "输出 JSON 键："
        '`has_front`（bool，是否含人像面）、`has_back`（bool，是否含国徽面）、'
        '`id_valid_until`（string，有效期止，格式 YYYY-MM-DD 或原文如「长期」）、'
        '`extraction_confidence`（0~1 小数）。'
        "若无法识别身份证，将 has_front/has_back 置 false，confidence 取低值。"
    ),
    "lease_contract": (
        "文档类型：房屋租赁/场地租赁合同。提取承租人名称与租赁期止。"
        "输出 JSON 键："
        '`lessee_name`（string，承租人全称）、`valid_until`（string，到期日 YYYY-MM-DD 或原文）、'
        '`extraction_confidence`（0~1）。'
    ),
    "property_rights": (
        "文档类型：不动产权证/房产证等产权证明。提取权利人名称与如有则登记的有效期/使用期限。"
        "输出 JSON 键："
        '`owner_name`（string）、`valid_until`（string 或空字符串若未载明）、'
        '`extraction_confidence`（0~1）。'
    ),
    "transaction_chain_document": (
        "文档类型：业务链交易材料（合同、发票、付款、物流等任一或组合）。"
        "输出 JSON 键："
        '`chain_index`（整数 1 或 2，表示第几条业务链；若无法区分填 1）、'
        '`contract_present`、`invoice_present`、`payment_present`、`logistics_present`（均为 bool，表示图中是否可见对应要素）、'
        '`extraction_confidence`（0~1）。'
    ),
    "financial_statement": (
        "文档类型：财务报表（资产负债表、利润表等）。"
        "输出 JSON 键："
        '`statement_kind`（字符串：`balance_sheet` 或 `income_statement`）、'
        '`period_bucket`（字符串：`prior_year` 表示上一年度完整报表；`recent` 表示最近一季或一月）、'
        '`entity_name`（string，报表主体名称）、'
        '`extraction_confidence`（0~1）。'
    ),
    "tax_return": (
        "文档类型：纳税申报表。"
        "输出 JSON 键："
        '`period_bucket`（`prior_year` 或 `recent`）、'
        '`extraction_confidence`（0~1）。'
    ),
    "tax_payment_certificate": (
        "文档类型：完税证明。"
        "输出 JSON 键："
        '`period_bucket`（`prior_year` 或 `recent`）、'
        '`extraction_confidence`（0~1）。'
    ),
    "tax_invoicing_limit_screenshot": (
        "文档类型：税务开票额度/票种核定截图。"
        "输出 JSON 键："
        '`extraction_confidence`（0~1）、`note`（string，可选简短说明）。'
    ),
    "system_subaccount_evidence": (
        "文档类型：电商/系统后台子账号或访问路径截图。"
        "输出 JSON 键："
        '`access_path_present`（bool）、`subaccount_id`（string，可选）、'
        '`extraction_confidence`（0~1）。'
    ),
}

LICENSE_SYSTEM = (
    "你是资质材料 OCR 助手。请从营业执照扫描件/照片中提取结构化字段，仅输出一个 JSON 对象，不要 Markdown。"
    "键必须仅包含以下可选字段（未识别则省略该键）："
    "`document_type` 固定为 `business_license`；"
    "`unified_social_credit_code`（18 位统一社会信用代码）；"
    "`legal_name`、`legal_representative`、`registered_capital`、`establishment_date`（YYYY-MM-DD）、"
    "`business_address`、`business_scope`、`valid_until`（营业期限，可为 YYYY-MM-DD 或「长期」）；"
    "`extraction_confidence`（0~1）；`warnings`（字符串数组，可选）。"
)

GENERIC_DOC_SYSTEM_PREFIX = (
    "你是资质材料 OCR 助手。根据用户给出的文档类型，从图片中抽取信息。"
    "仅输出一个 JSON 对象，不要 Markdown 代码围栏，不要解释性文字。"
)
