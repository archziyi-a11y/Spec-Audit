"""与 extraction_record.schema.json、rule_catalog document_type_catalog 对齐的枚举。"""

from __future__ import annotations

# 修改须同步 workspace/contract_docs/extraction_record.schema.json 与 rule_catalog.yaml
DOCUMENT_TYPE_IDS: frozenset[str] = frozenset(
    {
        "business_license",
        "id_card",
        "lease_contract",
        "property_rights",
        "financial_statement",
        "tax_return",
        "tax_payment_certificate",
        "tax_invoicing_limit_screenshot",
        "transaction_chain_document",
        "system_subaccount_evidence",
        "other",
        "unknown",
    }
)
