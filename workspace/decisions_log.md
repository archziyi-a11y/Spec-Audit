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

## D-POV-011

- **Context**:
  1. 《补全计划书》§3.4 **待闭合项**需在 `decisions_log` 与契约中**逐项钉死**，并与 Reasoning/ETL 迭代同步；团队确认按此执行（在 D-POV-003 已有临时默认策略基础上演进）。
  2. **F-SKL-001 / F-SKL-002** 仍待交付，而 **F-WEB-001** 已实现 **zip → `qualification_submission` → ETL → Reasoning** 的 HTTP 编排；**F-ETL-003～F-WEB-002** 已增强路由、财报 xlsx、coverage、HTTP 金标准测试。Skill 层须**复用**库内已有入口（`specaudit.etl`、`specaudit.reasoning`、与 `specaudit.web` 同源编排逻辑），**避免**与 Web 并行的第二套 bundle 实现。
  3. **验证层级**：在 **F-SKL-001/002 集成**与 **§3.4/阶段 C 业务真源钉死**完成之后，再开展 **真实味之轩 zip / 脱敏大材料包** 的环境级验收（密钥与数据不落 CI 默认路径）。
- **Choice**:
  - §3.4 闭合项的正式裁决与 schema 变更一律 **追加 D-xx** 或更新既有 D-POV-003 子条，并同步 `contract_docs`。
  - F-SKL-001：以 **`openclaw_skill_surface.yaml`** 为对外契约，交付 **可安装的 Skill 包** + 集成测，内部调用与 **F-WEB-001 等价的 Python API**（或抽取共享编排函数），不重复实现 ETL。
  - F-SKL-002：`qualification_submission` **目录构建**、`resolve_payload`、`.WeDrive` → `skill_error` / `ETL_PAYLOAD_UNREADABLE` 与 `error_codes` 对齐；依赖上游 bundle 行为以 **当前 ETL 实现**为准。
- **Rationale**: 保持「上下文闭环」与单一真源；集成成本可控。
- **Impact**: `features.json` 中 F-SKL-* 的 `scope_note` / `depends_on_features` / `plan_refs` 与 handoff 文档对齐；Integrator 验收顺序：**先库与 HTTP，再 Skill 封装**。

## D-RSN-004-001

- **Context**:《计划书》§3.4「审核基准日」与 `optional_context` 字段约定；D-POV-003 已有临时默认。
- **Options**:
  - 改为「提交日」「跑批日」等隐式基准
  - **保持** 显式字段 + 缺省回退
- **Choice**（**对 D-POV-003 子条 1 正式闭合，无策略变更**）：
  - **字段名**：`optional_context.audit_as_of_date`（`format: date`），为《计划书》中「有效期内」类比较的**唯一**请求级显式基准。
  - **缺失时**：使用同次输出的 `audit_result.checked_at` 的 **UTC 日历日**（与 `optional_context_schema.json` 描述一致）。
  - **不采用**：未传 `audit_as_of_date` 时改用 HTTP 接收日、材料包 zip 修改时间等替代真源（若产品未来需要，须另 **D-xx** 并扩展 schema + 实现）。
- **Rationale**: 可重复性（补全计划书 §1「可重复」）要求基准可声明；与现有实现 `audit_as_of_from_context` 一致。
- **Impact**: F-RSN-005～008 实现须继续以本口径读取基准日；契约层仅强化说明（见 `optional_context_schema.json` description）。

## D-RSN-004-002

- **Context**:《计划书》§3.4「主体名称对齐」；D-POV-003 子条 2 已有默认。
- **Options**:
  - 允许简称/别名模糊匹配
  - **保持** NFC + trim + 空白折叠 + **区分大小写** 相等
- **Choice**（**对 D-POV-003 子条 2 正式闭合，无算法变更**）：
  - **归一化**：Unicode **NFC** → 首尾 trim → **连续空白折叠为单空格** → 与对照串 **区分大小写** 比较相等（与 `bundle_rules.normalize_subject_name` 及租赁/产权/财报主体比对一致）。
  - **不自动**做括号全半角统一、公司后缀（「有限公司」/「有限责任公司」）剔除；此类边界进入 **`needs_manual_review`** 或后续 **D-xx** 扩展，不在本轮静默改口径。
- **Rationale**: 避免过拟合简称导致误判；机读约定见 `rule_catalog.yaml` → `subject_name_alignment`。
- **Impact**: ETL 侧 `entity_name` / `lessee_name` / `owner_name` 等应尽量减少前置歧义；Reasoning 侧禁止引入第二套归一化。

## D-RSN-004-003

- **Context**:《计划书》§3.2 列「负责人」身份证有效期；§3.2.1 表「一」仅列法人、实控人。
- **Options**:
  - 强制三类证件（法人/实控人/负责人）均独立提交
  - **保持** D-POV-003 子条 3：平台表优先，负责人非默认强制
- **Choice**（**对 D-POV-003 子条 3 正式闭合，无业务变更**）：
  - **对外/自动化真源**：以 **§3.2.1** 为准——至少法人、实控人身份证材料（同人一套即可）。
  - **负责人**：**不**作为 POV 自动化硬缺失默认项；若某渠道或活动要求负责人证件，须通过 **`optional_context.channel`**（或未来专用字段，另 **D-xx**）声明，并由 Integrator 在 `rule_catalog` / 实现中单独启用 **PLAN-3.2-G1** 扩展路径。
- **Rationale**: 与平台材料清单一致，避免与「同人一套」重复要求冲突。
- **Impact**: F-RSN-005 身份证簇规则默认覆盖法人/实控人；负责人加验为可选增强。

## D-RSN-004-004

- **Context**:《计划书》§3.2 与 §3.2.1 对财报、税务「时间窗口」表述并存；需自动化真源与 ETL 字段对齐。
- **Options**:
  - 以 §3.2「12 个月 / 截至上月」为自动化主口径
  - **保持** D-POV-003 子条 4：自动化以 **§3.2.1** 为准
- **Choice**（**对 D-POV-003 子条 4 正式闭合，无策略反转**）：
  - **Reasoning 自动化真源**：《计划书》**§3.2.1** —— **上一年度** + **最近一个季度或最近一个月**；税务：**纳税申报表**与**完税证明**均须覆盖 **上一年度** 与 **最近季/月**（与 §3.2.1-4.1 一致）。
  - **§3.2 五条**：其中财报「12 个月 / 截至上月」视为总述；若与 §3.2.1 字面冲突，**实现与金标准回归以 §3.2.1 为准**（与 D-POV-003 一致）。
  - **与 F-ETL-004 对齐**：`document_type=financial_statement` 的 `structured` 最小字段集见 **`docs/api/by-feature/F-ETL-004.md`** —— 至少 `entity_name`、`statement_kind`（`balance_sheet` \| `income_statement`）、`period_bucket`（`prior_year` \| `recent`）、`extraction_confidence`；Reasoning 按 `period_bucket` + `statement_kind` 组合校验「两份报表、时间窗、主体名」。
  - **税务**：各税务类 `document_type` 的 `structured.period_bucket`（或与 ETL 约定等价字段）须能区分「上一年度」与「最近季/月」覆盖；具体抽取形态随 ETL 演进，但**语义**须与本条一致。
- **Rationale**: 单一自动化真源；与已交付 xlsx 财报路径字段名对齐，减少跨模块歧义。
- **Impact**: F-RSN-007 实现时间窗规则时须引用本条 + F-ETL-004；`rule_catalog.yaml` 中 `structured_field_conventions.financial_statement` 为索引。

## D-RSN-004-005

- **Context**:《计划书》§3.2.1-3.1「两套业务链」「四流合一」；需最小可验字段与 `needs_manual_review` 策略。
- **Options**:
  - 仅做文档级 presence，不要求结构化四流标志
  - **采用** 布尔四元组 + 链索引（与现有实现一致）
- **Choice**:
  - **两套交易链**：以 `document_type=transaction_chain_document` 的 `structured.chain_index` **1 或 2** 区分两条链；每条链至少一条材料（实现已校验）。
  - **四流合一最小可验字段**（每条链在链内合并布尔 OR）：`contract_present`、`invoice_present`、`payment_present`、`logistics_present`（布尔或可解析为真的约定，见 `bundle_rules` `_parse_bool`）。
  - **严格度**：`optional_context.four_flows_strictness`（**D-POV-010**）：`strict`（缺一为 **error** 级规则违反，通常导向 **fail**）｜`lenient`（warning，建议人工）｜`observe`（info，不自动否决）；未传时默认 **`strict`**。
  - **verdict**：四流未闭合时 **不一定** 在 schema 层强制为 `needs_manual_review`；以 **`rule_violations.severity` + 聚合逻辑** 为准（`strict` 下多为 **fail**，`lenient`/`observe` 可抬升为 **needs_manual_review**，与 D-POV-006「业务结论不阻断 CI」区分）。
- **Rationale**: 与 `bundle_rules._check_transaction_chains` 已落地逻辑一致，避免契约与代码双轨。
- **Impact**: F-RSN-008 若调整聚合策略须与本条及 D-POV-010 一致；ETL 须尽量填充四布尔与 `chain_index`。

## D-RSN-004-006

- **Context**:《计划书》§3.2-4 / §3.4「产权证明无明确有效期时的判定策略」。
- **Options**:
  - 无有效期一律 **fail** 或一律 **pass**
  - **采用** 分层：归属优先，有效期缺失则**不因「有效期」单独否决**
- **Choice**:
  - **归属**：`property_rights.structured.owner_name` 经 **D-RSN-004-002** 归一化后与营业执照 `legal_name` **须一致**，否则 **error**。
  - **`valid_until` 缺失或空白**：**不**触发「产权已过期」类 **error**；在通过归属校验的前提下，**视为满足**《计划书》「有效期」维度的自动审查（与 `bundle_rules._prop_ok` 一致：缺省 `valid_until` → 真）。
  - **`valid_until` 可解析且已过期**：**error**（不满足在审基准日仍有效）。
  - **`valid_until` 不可解析**：**warning**（不单独因解析失败判过期，与身份证 `unparsed` 策略同类）。
- **Rationale**: 权属证明常无「有效期」字段；业务上优先抓归属与明显过期，避免误杀。
- **Impact**: F-RSN-006 若增强「无有效期则强制人工」须新 **D-xx** 并改实现与契约。

## D-RSN-004（索引）

- **Context**: Feature **F-RSN-004** 交付收口。
- **Choice**: §3.4 六项待闭合项分别由 **D-RSN-004-001～006** 钉死；其中 **D-RSN-004-001～004** 显式声明 **继承 D-POV-003 对应子条且无策略反转**。
- **Artifacts**: `workspace/contract_docs/rule_catalog.yaml`（`subject_name_alignment`、`structured_field_conventions`）、`optional_context_schema.json` / `audit_result_schema.json` / `reasoning_input.schema.json`（描述性修订）、`docs/api/by-feature/F-RSN-004.md`。
- **Impact**: F-RSN-005～008 开工前必读本节与上述 D-RSN-004-*。

## D-ETL-005

- **Context**: Feature **F-ETL-005**（味之轩 M1）；多模态 API 对单图字节/边长有限制，易触发 `OversizeImage` 类错误。
- **Choice**: 在 **入多模态前** 对栅格图像执行可配置策略：**最长边缩边** + **JPEG 质量阶梯压缩**至目标字节上限；策略异常时 **回退原图** 并输出 **`mm_*` 告警**，不阻断抽取主路径。环境变量真源：**`SPECAUDIT_MM_IMAGE_POLICY_ENABLED`**、**`SPECAUDIT_MM_MAX_EDGE`**、**`SPECAUDIT_MM_MAX_BYTES`**、**`SPECAUDIT_MM_JPEG_QUALITY_*`**（默认值与语义见 **`docs/api/by-feature/F-ETL-005.md`**）。
- **Impact**: 执照 VLM、通用文档 VLM、视觉分类等入口统一经 **`prepare_image_for_multimodal`**；与阿里云专项 OCR 主路径解耦。

## D-ETL-006

- **Context**: Feature **F-ETL-006**（味之轩 M2）；`business_license` 需稳定非 stub 结构化，且云与 VLM 路径需可区分、可诊断。
- **Choice**: **阿里云 RecognizeBusinessLicense** 优先；云为空/不可用/栅格化失败时 **回退 VLM**（大图策略见 **D-ETL-005**）。在 `warnings` 中记录 **回退原因**（`aliyun_ocr_*_fallback_vlm`）与 **`primary_extractor:aliyun_ocr` / `primary_extractor:vlm_fallback`**；契约顶层字段不变。
- **Impact**: 运维与排障可依据 `warnings` 判断主抽取路径；失败仍经 `structured.etl_error` 与 `ETL_*` 码诊断。

## D-ETL-007

- **Context**: Feature **F-ETL-007**（味之轩 M4 · ETL）；需在 Route 阶段降低 **`document_type=unknown`**，并与 **F-WEB-004**（zip 路径 hint）分工。
- **Choice**: **`route_strategy`**、**`no_hint_fallback`**、**`_route_one_file`** 内通用 OCR 关键词启发与 **视觉路由** 衔接；本轮以 **`tests/etl/test_qualification_bundle.py`** 回归固化上述行为；契约语义不扩展枚举除非另记 **D-xx**。
- **Impact**: unknown 相关行为可单元验收；全量材料包 unknown 统计仍以计划书与 Web 侧验收为准。

## D-RSN-009

- **Context**: Feature **F-RSN-009**（味之轩 M3 · reasoning）；材料可能以 **两条 `id_card` 各一面** 呈现，需与 **D-RSN-004-003**、**`PLAN-3.2.1-1.1` / `PLAN-3.2-G1`** 一致验收。
- **Choice**: 在 **`bundle_rules._check_id_cards`** 内按 **同人**（优先 **`id_number`**，其次归一化 **`holder_name`**，再 **`role`**，最后行索引）聚合 **`has_front`/`has_back`**；**不同人**不得拼成一套；**仅当存在显式 role** 时做法人/实控人（及渠道可选负责人）角色完整性校验（继承 **D-RSN-004-003**）。
- **Impact**: 同人拆文件不误杀；异人互补仍 **fail**；详见 **`docs/api/by-feature/F-RSN-009.md`**。

## D-WEB-004

- **Context**: Feature **F-WEB-004**（味之轩 M4 · web）；zip 解压后需由 **路径** 推断 **`document_type_hint`**，并与 **F-ETL-007** Route 层互补。
- **Choice**: 扩展 **`zip_import._guess_document_type_hint`** 中文关键词；**`完税证明`** 在文件名维度优先 **`tax_payment_certificate`**；**`_should_ignore_path`** 过滤常见 OS/归档元数据，避免进入 **`files`**。
- **Impact**: 味之轩材料包 **`unknown`** 占比下降；规则演进见 **`docs/api/by-feature/F-WEB-004.md`**。

## D-WEB-003

- **Context**: Feature **F-WEB-003**（味之轩 M5 · web）；需 **HTTP 全链路** 与 **`inspect_bundle_from_zip`** 同 env、同 zip 对照，并写入计划书 §5。
- **Choice**: 以 **`docs/api/by-feature/F-WEB-003.md`** 为 M5 基线真源；**2026-03-27** 对 **`workspace/data/味之轩材料.zip`** 记录 **`audit_id`、`verdict`、主要 `rule_violations`**，与 inspect 摘要（如 **`unknown`、extraction 计数**）交叉可读。
- **Impact**: Integrator 可复现对照命令；后续迭代以 §5 表与 by-feature 为回归锚点。

<!-- 后续架构选型（VLM 供应商、OpenClaw 版本）请追加 D-POV-00x -->
