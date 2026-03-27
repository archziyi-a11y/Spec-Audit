# F-SKL-001 — 会话首条消息（全文复制）

你是 **Feature Unit / Integrator**，**仅**负责 **`F-SKL-001`**，模块 **`openclaw_skill`**。

## 规范真源（实现前必读）

1. **`docs/api/by-feature/F-SKL-001.md`** — 范围、与 F-WEB 关系、验收命令（**主文档**）。
2. `workspace/features.json` → **F-SKL-001**、`depends_on_features`。
3. **`workspace/decisions_log.md` → D-POV-011**（复用 web 编排，禁止双写 bundle）。
4. **`workspace/contract_docs/openclaw_skill_surface.yaml`** — 入口与 `audit_result`/`skill_error` 互斥。
5. `src/specaudit/web/` — 仅作 **编排参考**（勿改 `web` 的 owned_paths，除非另开 Feature）。

## 硬约束

- 只在 `workspace/context_map.json` 中 **openclaw_skill** 的 `owned_paths` 内改动：`src/specaudit/openclaw_skill/**`、`tests/openclaw_skill/**`。
- **复用** `specaudit.etl`、`specaudit.reasoning`；与 **F-WEB-001** **同源或抽取共享函数**，**禁止**并行实现第二套 `bundle` 流水线。
- 契约与 **`openclaw_skill_surface.yaml`** 一致；**`audit_result` 与 `skill_error` 互斥**。

## 任务

交付 **OpenClaw Skill 最小可运行包** + **`audit_agent_qualifications`** 入口；集成测 **样例资质 → 审核结果**；集成级 Topology **落证据**（非 block，D-POV-004）。

## 文档交付物

- 复制 `docs/api/FEATURE_UNIT_PROMPT.md`，**`{{FEATURE_ID}}` → `F-SKL-001`**。
- **`docs/api/by-feature/F-SKL-001.md`** 已由 Architect 写好骨架；若实现与文档有差异，**在本 Feature 内更新该 md**。

## 交付报告

按 `enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`；Topology 证据路径见 `quality_gates_baseline.topology_gate_artifacts`。
