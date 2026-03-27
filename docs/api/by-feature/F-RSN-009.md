# F-RSN-009 — 味之轩 M3：身份证正反/同人两套图

## Summary

在 **两张 `id_card` 各一面** 等材料形态下，使 **`PLAN-3.2.1-1.1` / `PLAN-3.2-G1`** 与 **D-RSN-004-003** 可执行；实现或规则在 **`bundle_rules._check_id_cards`**，必要时 **D-xx**。

## Contract

- `audit_result_schema.json`、`rule_catalog.yaml`、`optional_context_schema.json`

## Test Plan

- `pytest tests/reasoning/**`
- `pytest tests/reasoning/test_f_rsn_009.py`（M3 身份证同人/异人）

## 实现细节

**位置**：`bundle_rules._check_id_cards`。

- **同人正反面聚合**：多条 `id_card` 的 `structured` 先按 **身份键** 合并 `has_front` / `has_back`（OR 聚合）。身份键优先级：**`id_number`（及等价字段）** → **`holder_name`（归一化）** → **`role`**（规范化）→ 退化到行索引，避免「两条各一面、同一证件号」被当成两套不完整材料。
- **完整性判定**：若任一身份键上 **`front` 与 `back` 同时为真**，则满足「同人一套正反面」；**`PLAN-3.2.1-1.1`** 不因拆文件单独误杀。
- **异人不得拼合**：不同证件号/姓名的人各持一面时，**不会**合并为一套；仍报 **`PLAN-3.2.1-1.1`**（「须含正反面」）。
- **D-RSN-004-003 角色策略**：仅当材料中**至少一条** `id_card` 显式给出可解析 **role** 时，才对 **法人 / 实控人**（及渠道可选 **负责人**）做「角色齐全」校验；无显式 role 时不额外要求各角色各一套证。

## 测试证据（本地）

- `pytest tests/reasoning/test_f_rsn_009.py tests/reasoning/test_f_rsn_005.py`：**5 passed**
- `pytest tests/reasoning`：**36 passed**

### 验收命令

```bash
python -m pytest tests/reasoning/test_f_rsn_009.py tests/reasoning/test_f_rsn_005.py -q
python -m pytest tests/reasoning -q
```

---

**未覆盖其他 Feature；合并由 Integrator 负责。**
