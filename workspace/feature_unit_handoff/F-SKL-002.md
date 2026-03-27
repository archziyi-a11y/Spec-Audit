# F-SKL-002 — 会话首条消息（全文复制）

你是 **Feature Unit / Integrator**，**仅**负责 **`F-SKL-002`**，模块 **`openclaw_skill`**。

## 规范真源（实现前必读）

1. **`docs/api/by-feature/F-SKL-002.md`** — 材料包、错误路径、与 ETL 兼容性、测试要求（**主文档**）。
2. `workspace/features.json` → **F-SKL-002**。
3. **`workspace/decisions_log.md` → D-POV-011**。
4. **`workspace/contract_docs/qualification_submission.schema.json`**
5. `workspace/docs/计划书.md` §3.1、`workspace/docs/补全计划书.md` 阶段 A。

## 硬约束

- `owned_paths`：`src/specaudit/openclaw_skill/**`、`tests/openclaw_skill/**`。
- **`qualification_submission` 构建**须与 **`qualification_submission.schema.json`** 及当前 **ETL**（**F-ETL-003** 路由、**F-ETL-004** xlsx 等）**兼容**。
- `.WeDrive` / 不可解析 `payload_ref` → **`skill_error`** 或下游 **`ETL_PAYLOAD_UNREADABLE`**，**`error_codes` 与全仓一致**。

## 任务

目录/宿主 → submission；集成测：**WeDrive 占位**、**不可解析 payload**、**空 files**、**ETL bundle 全链路**；Skill README 含 **skill_error 码对照表**。

## 与 F-SKL-001

可并行或串行；若共享 **submission 构建**，建议 **先抽共用函数** 再分包（见 **F-SKL-002.md**「与 F-SKL-001 的协作」）。

## 文档交付物

- `docs/api/FEATURE_UNIT_PROMPT.md` 中 **`{{FEATURE_ID}}` → `F-SKL-002`**。
- **`docs/api/by-feature/F-SKL-002.md`** 已有骨架；实现后 **更新该 md** 与 Skill README。

## 交付报告

同 `enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`；集成级 Topology 非 block 须落证据。
