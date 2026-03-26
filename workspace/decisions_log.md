# Decisions Log — SpecAudit 代理商资质 POV

使用格式：`Context -> Options -> Choice -> Rationale -> Impact`

## D-POV-001

- **Context**: 工作流资产落地与仓库布局
- **Options**:
  - 仅在 `docs/` 保留叙述性计划
  - 在 `workspace/` 根目录按企业模板落 `tech_stack`、`context_map`、`contract_docs`、`features.json`
- **Choice**: 在 `workspace/` 根目录落模板文件，`docs/计划书.md` 作为总览与启动指令
- **Rationale**: 满足「状态驱动」；Agent 与门禁可直接引用具名文件
- **Impact**: 源码目录 `src/specaudit/{etl,reasoning,openclaw_skill}/` 待创建；与 `context_map.owned_paths` 对齐

## D-POV-002

- **Context**: 包管理与 Python 版本
- **Options**: pip / poetry / uv
- **Choice**: `tech_stack.yaml` 暂写 `uv`（可在环境就绪后改）
- **Rationale**: 与计划书中现代 Python 工具链一致；可快速调整
- **Impact**: 根目录 `pyproject.toml` 已由阶段二落地（D-POV-007）；若改包管理器或 Python 下界须更新本日志

## D-POV-003

- **Context**: 《计划书》已固化全量平台审核标准（§3.2、§3.2.1），而 `contract_docs` 曾长期等价于「单执照 POV」心智，易造成团队误读。
- **Options**:
  - 仅口头声明「尚未做全量」
  - 在 `context_map`、`features`、契约与本文显式标注子集边界与演进路线，并引入材料包/bundle/rule_catalog
- **Choice**:
  - **当前契约覆盖范围 = 《计划书》的 POV 子集 + 演进轨**：已实现可机器读的 `qualification_submission` / `qualification_bundle` / `extraction_record`、`reasoning_input` 的 **qualification_bundle 主路径**（保留 `structured_license` 兼容）、`rule_catalog.yaml` 绑定 **rule_id ↔ §3.2 / §3.2.1**；全量专项 schema 与规则引擎随 **F-ETL-002、F-RSN-002、F-SKL-002** 落地。
  - **§3.4 待闭合项的临时默认策略**（在业务方修订前，实现与测试可依赖）：
    1. **审核基准日**：若 `optional_context.audit_as_of_date` 有值则用之；否则使用本次 `audit_result.checked_at` 的 **UTC 日历日** 作为有效期类规则的比较基准（已写入 `optional_context_schema.json` 说明）。
    2. **主体名称对齐**：正式归一化规则未定前，实现采用 **Unicode NFC + trim + 连续空白折叠** 后的 **区分大小写字符串相等** 作为默认；需 `needs_manual_review` 的边界案例记入测试与后续 D-xx。
    3. **负责人 vs 法人/实控人**：平台表（§3.2.1）未单列负责人材料；**自动化默认**不强制独立负责人证件，除非 `optional_context` 或渠道配置显式要求；若 §3.2 与 §3.2.1 冲突，以 **§3.2.1 平台表** 为对外展示真源，§3.2 负责人要求通过 **PLAN-3.2-G1** 扩展或人工策略消化。
    4. **财报与税务时间窗口**：在《计划书》§3.2 与 §3.2.1 字面并存期间，**自动化规则以 §3.2.1 为准**（上一年度 + 最近一个季度或最近一个月；税务申报表与完税证明均覆盖上一年度与最近季/月）；§3.2 五条中的「12 个月 / 截至上月」视为总述，若与 3.2.1 冲突，**实现与黄金用例以 3.2.1 对齐**，直至产品统一修订《计划书》。
- **Rationale**: 避免「契约已等于全量合规」的误读；把缺口拆成可交付 feature，并把可执行的默认策略从空谈落到 schema + 日志。
- **Impact**: Integrator / Feature Unit 须按 `features.json` 分阶段验收；新增或改名 `rule_id` 须同步 `rule_catalog.yaml`；`audit_result.rule_violations.rule_id` 推荐 `PLAN-*` 前缀。

## D-POV-004

- **Context**: Architect 步骤 4 要求为每个 feature 写清 DoD 与质量门禁（测试、lint/typecheck、文档、Topology Gate）。
- **Options**:
  - 仅保留叙述性 DoD 列表
  - 在 `features.json` 为每个 feature 增加结构化 `quality_gates`，并与 `tech_stack.yaml` 对齐
- **Choice**: 在 `features.json` 增加根级 `quality_gates_baseline`（命令提示、阻断总策略、Topology 产物路径）及每个 feature 的 `quality_gates`（tests/ruff/mypy/contract_docs_sync/documentation/topology_gate，含 `block_on_fail` 与 `gate_trigger`）。
- **Rationale**: Feature Unit / Integrator 可直接按字段执行预合并检查，减少口头口径漂移。
- **Impact**:
  - **模块级**（F-ETL-*、F-RSN-*）：`topology_gate.block_on_fail=true`，未 pass 不得标 done。
  - **集成级**（F-SKL-*）：`topology_gate.block_on_fail=false`（与既有「非 block」一致），但必须写入证据与 `decision_reason`。
  - **mypy**：仅当仓库已配置 mypy 时对 `block_on_fail` 生效；未配置前不因 typecheck 阻断（与 tech_stack「若启用」一致）。

## D-POV-005

- **Context**: Architect 步骤 5 要求为每个 feature 指定门禁触发范围（模块级：Feature Unit 交付前；集成级：Integrator 合并前）。
- **Options**:
  - 仅口头约定
  - 在 `features.json` 固化 `trigger_scope` 与总表 `architect_step5_trigger_matrix`
- **Choice**: 在 `quality_gates_baseline` 增加 **trigger_matrix**（模块级/集成级 feature 列表、执行顺序规则）；在每个 feature 的 `quality_gates` 内增加 **`trigger_scope`**（tier、when、executor、merge_policy、suggested_ci）。
- **Rationale**: CI 与人工验收可据此配置「何时跑哪套 gate」，避免模块未收口即合并集成。
- **Impact**: **ordering_rule** 明确 F-SKL-* 依赖上游模块级 gate；与 D-POV-004 的 Topology 阻断策略兼容。

## D-POV-006

- **Context**: Architect 步骤 6 要求将关键取舍写入 `decisions_log.md`，并**显式定义观察窗策略与阻断策略**（与步骤 4～5 的门禁字段对齐，避免执行时歧义）。
- **Options**:
  - 分散在 D-POV-003～005 中隐含理解
  - 单条决策集中定义「何时只观察、何时硬阻断、如何豁免」
- **Choice**: 采用下列 **观察窗** 与 **阻断** 规约（POV 阶段有效；收紧时须新増 D-xx）。

### 观察窗策略（Observation）

| 场景 | 行为 | 产物/记录 |
|------|------|-----------|
| **集成级 Topology Gate**（F-SKL-001 / F-SKL-002） | **默认观察不阻断合并**：允许 `gate_decision=warn` 或等价状态合并入默认分支 | 必须更新 `features.json` 对应 `topology_gate_evidence`（含 `decision_reason`、三件套路径见 `quality_gates_baseline.topology_gate_artifacts`） |
| **模块级 Topology Gate**（F-ETL-* / F-RSN-*） | **非观察窗**：结果用于 **硬门禁**（见下表阻断策略） | `gate_decision=pass` 或经本节 **豁免** 方可标 done |
| **业务结论 `verdict=needs_manual_review`** | **不阻断** CI/合并；属 **审核输出语义**，由产品/运营接手 | 须在测试或样例中区分「门禁失败」与「业务需人工」 |
| **契约演进（新增 document_type / rule_id）** | **短观察窗**：允许在 **同一 PR** 内同时改 `contract_docs` + 实现 + `rule_catalog`；跨 PR 改契约须先合并契约或记 D-xx 说明兼容期 | Integrator 在合并前核对 `contract_docs_sync` 列表 |
| **外部依赖（VLM 超时、限流）** | **不观察**：须走 **ETL 失败语义**（`error_envelope` / `etl_error`），禁止静默当 pass | 与 `qualification-pipeline.yaml` error_policy 一致 |

### 阻断策略（Block）

| 条件 | 阻断对象 | 例外/豁免 |
|------|----------|-----------|
| `pytest` 未通过（各 feature `quality_gates.tests` 范围） | 对应 feature **不得** `status=done`；模块级未 done 则 **ordering_rule** 视情况阻塞集成验收 | 无自动化豁免；修复或缩小范围并更新 DoD 须新 D-xx |
| `ruff` 未通过 | 同上 | 同上 |
| `mypy`（**仅当仓库已配置**）未通过 | 同上 | 未配置 mypy 时 **不** 因 typecheck 阻断（D-POV-004） |
| 实现与 `contract_docs_sync.must_match_implementation` 不一致 | 同上 | 仅当 **先合并契约修订** 或 **Architect + Integrator 双签豁免** 并追加 **D-xx（含理由与截止日期）** |
| 模块级 `topology_gate.block_on_fail=true` 且未 pass | **不得** 标 done | **豁免**：Architect 书面同意 + 本条追加 **D-xx**，并在 `topology_gate_evidence.decision_reason` 写明豁免号与风险 |
| 集成级测试或契约同步失败（F-SKL-*） | **不得合并** 默认分支/发布包 | Topology warn **不** 自动豁免测试失败；测试失败仍属硬阻断 |
| 防偏航（`tech_stack.yaml` notes） | 新增中间件/供应商未过 Architect 必要性讨论 | 须先讨论并 **D-xx** 再进仓库依赖 |

### 与既有决策的索引

- 契约子集与 §3.4 临时默认：**D-POV-003**
- 门禁字段与模块/集成 Topology 是否 block：**D-POV-004**
- 何时跑模块级 vs 集成级 gate、先后顺序：**D-POV-005**

- **Rationale**: 把「能合并但不能假装全绿」与「模块必须真绿再集成」写成可执行表，减少 POV 期误合并与误标 done。
- **Impact**: Integrator 合并 checklist 须显式核对本节；Feature Unit 标 done 前核对阻断表；若要 **全局改为集成级也 block Topology**，须新 D-xx 并改 `features.json`。

## D-POV-007

- **Context**:《计划书》**阶段二 — 任务初始化**：环境自检与 **`workspace/contract_docs/` 基线冻结**。
- **Options**:
  - 仅声明「可以开始写代码」
  - 落地根目录 `pyproject.toml` + `src/specaudit/{etl,reasoning,openclaw_skill}` + 可运行 `pytest`/`ruff`/`mypy`，并在本文锁定契约文件清单
- **Choice**:
  - **Python 工程**：仓库根 `pyproject.toml`（`requires-python>=3.11`，运行时依赖 pydantic/httpx/Pillow；开发依赖 pytest/ruff/mypy）；包路径 `src/specaudit/...`，与 `context_map.json` 一致。
  - **自检**：`pytest tests`、`ruff check src tests`、`mypy src/specaudit` 在阶段二收尾时 **均已通过**（占位测试 + 空包 docstring）。
  - **契约基线冻结 id**：`CONTRACT_BASELINE_POV_2026-03-25`。此后 **F-ETL-001 / F-RSN-001** 开发须以此快照为真理；任何破坏性变更须先 PR 契约并记 **新 D-xx**。
  - **纳入冻结清单的 `workspace/contract_docs/` 文件**（完整枚举）：
    - `audit_result_schema.json`
    - `business_license_schema.json`
    - `error_envelope.schema.json`
    - `error_codes.yaml`
    - `extraction_record.schema.json`
    - `module_boundaries.yaml`
    - `openclaw_skill_surface.yaml`
    - `optional_context_schema.json`
    - `qualification_bundle.schema.json`
    - `qualification_submission.schema.json`
    - `qualification-pipeline.yaml`
    - `reasoning_input.schema.json`
    - `rule_catalog.yaml`
  - **关联冻结**：`features.json`、`context_map.json`、`module_boundaries.yaml`、`qualification-pipeline.yaml` **版本与上述契约一致**；演进 feature（F-ETL-002 等）可在**增量契约**上扩展，但不得在未修订本基线的情况下破坏 F-ETL-001/F-RSN-001 已承诺分支。
- **Rationale**: 满足阶段二「验证框架 + 锁定绝对真理」；与 D-POV-003 子集叙事一致。
- **Impact**: Feature Unit 可并行启动 F-ETL-001 / F-RSN-001；Integrator 以本 id 为合并前契约 diff 参照。

## D-POV-008

- **Context**: Integrator 首次验收 **F-ETL-001** 时，Feature Unit 交付了 **无独立 Topology 图引擎** 情境下的 **gate_decision=pass** 与 `reports/topology-gate-*.json/sarif/metrics` 占位产物；与「理想态 = DAG/SARIF 由引擎生成」存在差距，需在仓库层**显式合法化 POV 占位策略**，避免后续 Agent 反复争论「算不算过门禁」。
- **Options**:
  - 要求必须有真实 Topology 引擎才算 pass（阻塞 POV）
  - **POV 允许模块级占位 pass**：在 **pytest/ruff/mypy + 人工边界核对（import/owned_paths）** 通过的前提下，`gate_decision=pass`，并在 `decision_reason` 与三件套产物中标注 `placeholder: true`；接入真实引擎后**覆盖**同路径产物并更新 `policy_version`
- **Choice**: 采用 **选项 B**，并约定：
  1. **产物路径**：Topology Gate 三件套位于**仓库根** `reports/`（不是 `workspace/reports/`）；`features.json` 中 `topology_gate_evidence` 使用相对仓库根的 `reports/...`（与 `quality_gates_baseline.topology_gate_artifacts` 一致）。
  2. **模块级（F-ETL-* / F-RSN-*）**：占位 pass **仍受 D-POV-006 阻断表约束**——若 **pytest/ruff/契约同步** 任一失败，**不得**因 Topology 占位而标 done；Topology 占位 **不** 豁免测试失败。
  3. **policy_version**：建议格式 `D-POV-004+D-POV-006-module-tier+D-POV-008-placeholder` 或在 `topology-gate-result.json` 内带 `version: 0.0-placeholder`。
  4. **后续升级**：接入 `topology_assets_pack_*` 或 CI 图扫描后，用**引擎输出覆盖**占位文件，并将 `placeholder` 标记为 false；若引擎结果为 block/warn，按 D-POV-006 更新合并策略并记 **新 D-xx**。
- **Rationale**: F-ETL-001 交付已证明工程可跑；缺省 Topology 引擎不应无限期阻塞 POV，但必须在 decisions_log 留痕以免「假绿」。
- **Impact**: Integrator 审查清单增加：**核对 `reports/topology-gate-result.json` 中 stats.placeholder 或等价字段**；Feature Unit 报告模板中「Topology 占位策略」与 D-POV-008 对齐即视为合规。

## D-POV-009

- **Context**: 接入 **Topology 检查包 / 图门禁引擎**（替代或补充 D-POV-008 占位产物）需要一组运行时依赖。
- **Choice**: 在根目录 `pyproject.toml` 增加可选依赖组 **`[topology]`**：`networkx`、`rich`、`typer`、`PyYAML`、`jsonschema`（版本下界见文件）；**`pydantic`** 已在主依赖 **core** 中，不重复列入 optional。`workspace/tech_stack.yaml` 增加 **`dependencies.topology_gate`** 列表与之一致，便于与计划书/门禁文档对照。
- **Install**: `pip install -e ".[dev,topology]"` 或 `uv pip install -e ".[topology]"`。
- **Impact**: 默认 POV 最小安装仍可不装 topology；CI 若跑真实 Topology 流水线，在对应 job 中启用 `[topology]`。

## D-POV-010

- **Context**: `four_flows_strictness` 用于控制《计划书》§3.2.1-3.1“四流合一”核验严格度，并需与 Reasoning verdict 语义联动。
- **Options**:
  - strict：缺一视为 `error`（verdict=fail）。
  - lenient：缺一视为 `warning`（verdict=needs_manual_review）。
  - observe：仅记 `info`（verdict=needs_manual_review）。
- **Choice**:
  - 未提供时默认 `strict`；
  - qualification_bundle 主路径使用 `optional_context.four_flows_strictness` 作为 mode。
- **Rationale**: 避免产品侧在规则“观测 vs 阻断”语义上重复解释；把可配置严格度直接投影到 `rule_violations.severity` 与 `verdict`。
- **Impact**: `workspace/contract_docs/optional_context_schema.json` 与 `src/specaudit/reasoning/models.py` 增加字段，并由 `src/specaudit/reasoning/bundle_rules.py` 映射到 error/warning/info。

<!-- 后续架构选型（VLM 供应商、OpenClaw 版本）请追加 D-POV-00x -->
