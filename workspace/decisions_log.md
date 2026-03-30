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

## D-RSN-010

- **Context**: Feature **F-RSN-010**（P0/P1 分阶段）；旧 **`short_circuit_on_p0_hard_missing`** 若在包级缺类后立即返回，会跳过阶段 1 中执照子审核等门禁段，与「门禁段跑满」目标不一致。
- **Choice**: 引入 **`optional_context.audit_depth`**：`p0_gate` | **`p1_full`（默认）**；**`audit_qualification_bundle`** 先执行阶段 1（包级缺类 + 执照子审核），**仅在阶段 1 结束后** 若 **`p0_gate`** 则返回，**`p1_full`** 继续阶段 2（`_check_id_cards`～`_check_tax`）。兼容旧字段组合（**`enable_package_coverage` + `coverage_profile=p0_screening` + `short_circuit_on_p0_hard_missing`**）映射为 **`p0_gate`**。
- **Choice（门禁业务语义补充）**: **`p0_gate`** 下执照**已过期**（`PLAN-3.2-G2`）记为 **warning**（整体倾向 **`needs_manual_review`**），不因过期单独 **`fail`**；**`p1_full`** 下过期仍为 **error**。`audit_structured_license(..., audit_depth=...)` 由 **`_audit_depth`** 解析后传入，与旧字段映射一致。
- **Impact**: 契约见 **`contract_docs/optional_context_schema.json`**；行为与矩阵见 **`docs/api/by-feature/F-RSN-010.md`**。

## D-RSN-011

- **Context**: Feature **F-RSN-011** 要求在执照子路径落实「门禁缺件完整列表」：`audit_structured_license` 不能因命中首条硬缺失（如 `MISSING_USCC`）提前返回而漏报并存缺件（如 `MISSING_VALID_UNTIL`）。
- **Choice**:
  - 将 `audit_structured_license` 调整为 **收集式缺件**：先独立判定并累积 `MISSING_USCC` 与 `MISSING_VALID_UNTIL`，再一次性返回 `hard_missing`。
  - 钉死优先级：**缺件优先于过期**。当 `hard_missing` 非空时直接按 fail 返回，不再对同字段额外产出过期结论；仅在无缺件语义时进入 `validity_status` 的 `unparsed/expired` 分支。
  - 与 F-RSN-010 **正交保留**：`audit_depth` 下过期 severity 语义不变（`p1_full=error`, `p0_gate=warning`）。
- **Rationale**: 对齐《门禁缺件完整列表实施计划》§3/§5 与 handoff 验收矩阵（R1-R5），提升执照缺件可解释性且不改变既有阶段编排。
- **Impact**: `audit_result.hard_missing` 字段形状不变（仍为数组），仅允许元素个数在执照路径增加；新增 `tests/reasoning/test_f_rsn_011.py` 覆盖聚合与回归行为。

## D-WEB-003

- **Context**: Feature **F-WEB-003**（味之轩 M5 · web）；需 **HTTP 全链路** 与 **`inspect_bundle_from_zip`** 同 env、同 zip 对照，并写入计划书 §5。
- **Choice**: 以 **`docs/api/by-feature/F-WEB-003.md`** 为 M5 基线真源；**2026-03-27** 对 **`workspace/data/味之轩材料.zip`** 记录 **`audit_id`、`verdict`、主要 `rule_violations`**，与 inspect 摘要（如 **`unknown`、extraction 计数**）交叉可读。
- **Impact**: Integrator 可复现对照命令；后续迭代以 §5 表与 by-feature 为回归锚点。

## D-ETL-013-M0

- **Context**: 全量计划 **§4 M0**（`规则保底与LLM增召回-全量实施计划.md`）要求版本化 **路由真值表**、**指标/对照步骤**、**基线报告模板与一次试跑归档**，且 **先于 F-ETL-010**。
- **Choice**:
  - **黄金包标识符（脱敏，不进仓完整客户 zip）**：`GOLDEN-WZX-M0`（味之轩类路径模式）、`GOLDEN-SDT-M0`（史大腿类）、`GOLDEN-HT-M0`（汇通类）。完整材料包由业务方保管；仓库仅保留 **路径模式真值** 与 **烟测 zip**（`tests/fixtures/m0_smoke_routing.zip`，无真实内容）。
  - **真值表路径**：`workspace/data/routing-baseline/packages/golden-*-m0.json`；字段 `expected_document_type_hint` 对齐 `src/specaudit/web/zip_import.py` 的 `_guess_document_type_hint`（zip 解压后写入 `document_type_hint`）。
  - **可复现校验**：`pytest tests/etl/test_routing_baseline_truth.py`；**仅规则** Route 对照与 `unknown`/ETL 码：`workspace/data/routing-baseline/RUNBOOK.md` + `scripts/m0_baseline_bundle_report.py`（`--rule-only`）。
  - **基线模板与试跑样例**：`workspace/data/routing-baseline/templates/M0-baseline-report.md`；`workspace/data/routing-baseline/samples/m0-bundle-report-smoke-2026-03-30.json`。
- **Rationale**: 为 **F-ETL-011** 提供可引用的 M0 真源；与真机模型/VLM 输出解耦（M0 以规则与可脚本化步骤为主）。
- **Impact**: **F-ETL-010** 不宜标 done 直至 handoff 约定之 **F-ETL-013 M0 checklist** 由 Integrator 验收；Topology Gate 证据由合并方按 `features.json` 写入。

## D-ETL-010-M1

- **Context**: Feature **F-ETL-010** M1；全量计划要求硅基流动等网关 **Base URL / Key / Model** 文档化，且 **Stub 默认不变**；真机单测 **mock 优先**，`pytest -m siliconflow` 可选联调。
- **Choice**:
  - **VLM Base URL 优先级**：`SPECAUDIT_OPENAI_BASE_URL` → `SPECAUDIT_SILICONFLOW_BASE_URL` → `https://api.openai.com/v1`（实现见 `vlm_factory._vlm_base_url`）。
  - **Classifier Base URL 优先级**：`SPECAUDIT_CLASSIFIER_OPENAI_BASE_URL` → `SPECAUDIT_OPENAI_BASE_URL` → `SPECAUDIT_SILICONFLOW_BASE_URL` → 官方默认（`classifier_factory._classifier_base_url`）。
  - **密钥**：仅环境变量；文档与示例 **占位符**；禁止写入仓库。
  - **真机测试**：`tests/conftest.py` 对 `@pytest.mark.siliconflow` 默认 `skip`；仅当命令行 `-m` 表达式包含 `siliconflow` 且非 `not siliconflow` 时取消跳过。
- **Rationale**: 与 `docs/api/VLM_INTEGRATION.zh-CN.md` §8 及硅基流动 OpenAI 兼容路径一致；避免未显式 `-m` 时 CI 误打外网。
- **Impact**: 联调文档以 **MiniMax-M2.5**（或控制台等价 ID）为示例模型名；超时仍由 `SPECAUDIT_VLM_TIMEOUT_SECONDS` / `SPECAUDIT_CLASSIFIER_TIMEOUT_SECONDS` 控制。

## D-ETL-010-M2

- **Context**: F-ETL-010 M2；每 **次** `extract_qualification_bundle`（一个 `submission_id`）需 **分类 / VLM 调用上限**；`fill_missing` / `override` 须与 **`optional_context` 或 env** 可解释组合；输出可观测 **hint_provenance**、**route_confidence**、**model_id 摘要**（无密钥）。
- **Choice**:
  - **预算**：`route_strategy.json`（及内置默认）中 `budgets.max_classifier_calls_per_submission` / `max_vlm_calls_per_submission`；`null` 或缺省表示不限制。超限时 **不发起**对应模型调用，并追加 `warnings`：`route_budget_exhausted:classifier` / `route_budget_exhausted:vlm`。执照路径 VLM 预算耗尽时返回 **`ETL_EXTRACT_FAILED`**（含 budget 说明），**不**用 Stub 伪造执照字段。
  - **策略矩阵（视觉分类 mode / 置信阈值）**：

| `optional_context.visual_classifier_mode` | `optional_context.visual_classifier_min_confidence` | 生效来源 |
|------------------------------------------|-----------------------------------------------------|----------|
| 有合法值 | 有合法值（0～1） | 二者均用请求字段 |
| 有合法值 | 缺省 | mode 用请求；阈值用 env `SPECAUDIT_CLASSIFIER_MIN_CONFIDENCE` |
| 缺省 | 有合法值 | mode 用 env `SPECAUDIT_CLASSIFIER_MODE`；阈值用请求 |
| 缺省 | 缺省 | 全部用 env（与 F-ETL-007 前向兼容） |

  - **ETL 入参**：`extract_qualification_bundle(..., optional_context=...)`；Web multipart 在解压 zip **前**解析 JSON 传入；JSON Skill 路径使用已校验的 `OptionalContext`。
  - **model 摘要**：非 Stub 时向该文件 `warnings` 追加 `etl_model_meta:vlm=<model_id>` / `etl_model_meta:classifier=<model_id>`，长度超过 80 字符截断并加 `...`（仅模型名，**禁止** Key）。
  - **按 document_type 分层预算**：本期 **不实施**；若产品需要，另开 D-xx 分期，避免与 handoff「每包总次数」并行膨胀。
- **Rationale**: 请求级策略与 Reasoning 共用同一 `optional_context` schema；预算在包级聚合，符合成本闸门叙事。
- **Impact**: `extraction_record.schema.json` 增加可选 `hint_provenance`、`route_confidence`；`optional_context_schema.json` 增加可选视觉路由字段。

## D-ETL-011

- **Context**: 全量计划 **§4 M3 / F-ETL-011** 要求 Route 层 **多候选**（可配置规则）+ **窄域分类**（模型输出限于候选 ∪ 全目录回退）+ **JSON 校验** + 与视觉合并 **顺序钉死**；并与 **M0 基线**可对照。
- **Choice**:
  - **候选规则真源**：`route_strategy.json`（及 `route_strategy._DEFAULT_STRATEGY`）内 **`route_candidate_rules`**：`path_segment_rules`、`filename_rules`、同目录邻文件 `document_type_hint` 加权（`sibling_hint_weight` / `max_sibling_scan`）、`max_path_chars` 防恶意超长路径。`enabled: false` 或整段缺省时分类器 allowlist = 全 **`DOCUMENT_TYPE_IDS`**。覆盖路径用 **`SPECAUDIT_ROUTE_STRATEGY_PATH`**（与既有策略一致）。
  - **窄域与校验**：在 **通用 OCR 补 hint 之后**、调用 **`merge_target_type_with_visual_route`** 之前，用 **`build_classifier_allowlist`**（`route_candidates.py`）计算 **`allowed_document_types`**（总含 `unknown`）。**`OpenAiDocumentClassifier`** 提示词仅列出 allowlist；响应经 **`classifier_json.coerce_classifier_json`**（Draft 2020-12 JSON Schema + allowlist）校验，非法类型 **不静默采纳** → `unknown` + `warnings`（如 `classifier_json_*`）。不支持新签名的分类器走 **TypeError** 回退路径，预测落在 allowlist 外则 **`visual_route_pred_not_in_allowlist_legacy_classifier`** 并 **`unknown`**。
  - **与 `merge_target_type_with_visual_route` 的合成顺序**（单文件 Route，与 `route_order` 一致）：**`path_hint`（submission `document_type_hint`）→ `generic_ocr_hint_optional`（若启用）→ 计算 **候选 allowlist** → **`visual_classifier_hint_optional`（窄域分类 + 与 hint 的 fill_missing/override）→ `no_hint_fallback`**。在 **fill_missing** 且路径/OCR 已给出类型时，视觉合并 **不改变** 解析类型，但 **保留** `warnings`（含 `route_candidate_allowlist:*`、模型 meta 等）以满足可观测性。
  - **M0 对照表**：归档路径 **`workspace/data/routing-baseline/reports/F-ETL-011-m0-comparison.md`**（模板 + 复现命令；**before** 列为规则-only M0，**after** 列为启用本 Feature 后的可填栏）。
- **Rationale**: 规则可配置、不绑单客户包名；模型只吃窄标签任务；失败路径与 **D-ETL-010-M2** 预算、`hint_provenance` 叙事兼容。
- **Impact**: `bundle._route_one_file` 传入 **`submission.files`** 以算邻文件；`DocumentTypeClassifier` 协议增加可选参数（默认兼容 Stub/测试桩）。

## D-ETL-008

- **Context**: 门禁缺件全景 **期 2** / **F-ETL-008**：执照 **`valid_until`/营业期限** 稳定进入 `structured`；路径可判时提高 **`business_license`** 命中；与 **F-ETL-006**（味之轩 M2 基线）分工需写明。
- **Choice**:
  - **期限规范化（与 `license_rules.validity_status` 对齐）**：在 `validate_license` 实现 `extract_valid_until_for_license_rules` 与 `finalize_business_license_structured`；在 **`bundle._extract_by_route`** 中，执照 **云 OCR 成功**与 **VLM 成功**两条路径写入 `structured` **前**均调用 finalize。
  - **云 OCR 字段合并**：`aliyun_ocr._coalesce_valid_period_from_inner` 汇总多版本 API 字段（如 `validToDate`、`validPeriod`、嵌套 `businessLicenseInfo`、起止拆分字段等），再交给 finalize 做范围文本截尾与日期 ISO 化。
  - **Route 候选**：`route_strategy.json`（及内置 `_DEFAULT_STRATEGY`）增加路径/文件名关键词 **`yyzz`、`biz_license`、`工商`、`主体资质`**；**通用 OCR hint** 在文本含 **「营业期限」** 时与执照关键词并列触发 `business_license` 倾向。
  - **与 F-ETL-006**：006 为 M2「执照稳定」契约与验收基线；008 为全景期 2 **专项扩展**（期限召回 + 路由），**不替代** 006；字段语义冲突以本 **D-ETL-008** 与后续 D-xx 为准。
  - **黄金包 E2E**：味之轩（或产品另行指定）在 **inspect / POST `/v1/audit/qualifications`** 上的 **`valid_until` 空率**由 Integrator 在 **F-ETL-011** 已合并主干上重跑并归档（见门禁全景 **§2.5**）。
- **Rationale**: 减少「仅 `validPeriod` 键名不一致」或「整段 `至` 范围文本」导致的 **`MISSING_VALID_UNTIL`**；路由侧补常见材料包路径缩写，与 **F-ETL-007 / F-WEB-004** hint 互补。
- **Impact**: `tests/etl/test_f_etl_008_valid_until.py`；**未**变更 `qualification_bundle.schema.json` 顶层；Reasoning **未**改裁决语义。

## D-RSN-012

- **Context**：门禁缺件全景 **期 1** / **F-RSN-012**：`business_license` 无法从 `extractions` 解析（`lic is None`）时，`hard_missing` 须并列 **`MISSING_DOC_TYPE_*`**（包级 P0 缺类）与 **`MISSING_BUSINESS_LICENSE`**；若 **`enable_package_coverage` 默认关**，线上易只见一条。
- **Options**：
  - **A**：保持默认 `enable_package_coverage=false`，仅文档与集成说明「要见包级缺类须显式开」；
  - **B**：**`audit_depth=p0_gate`** 时隐式启用与 **`coverage_profile=p0_screening`** 相同的包级缺类枚举，**不**改变默认 **`p1_full`**（未显式门禁时仍须显式 `enable_package_coverage` + `p0_screening` 才产出 `MISSING_DOC_TYPE_*`）。
- **Choice**：**B**（门禁 POV 默认可见多类缺件；金标准全量路径保持历史口径，除非显式开 coverage）。
- **Rationale**：与 **F-RSN-010** 一致：`p0_gate` 阶段 1 跑满后短路，不进入阶段 2；门禁调用方通常传 `audit_depth=p0_gate`，无需再记一层 coverage 开关即可得到「史大腿类」并列缺类叙事。
- **Impact**：
  - **`hard_missing` 顺序**（`bundle_rules.audit_qualification_bundle`）：先 **`extend(_p0_package_missing_items(...))`**（按 `P0_REQUIRED_DOC_TYPES` 迭代顺序），再在 **`lic is None`** 时 **`append(MISSING_BUSINESS_LICENSE)`**（恒为列表**最后一项**）。
  - **`optional_context_schema.json`**：`audit_depth` 描述补充 F-RSN-012 隐式包级 screening 说明；`coverage_profile` 补充与门禁组合的交叉说明。
  - **测试**：`tests/reasoning/test_f_rsn_012.py`（#S1～S3 与隐式门禁用例）。

## D-ETL-009

- **Context**：门禁缺件全景 **期 3** / **F-ETL-009**：ETL 失败路径 `map_etl_error_to_audit_result` 长期只产出 **单条** `hard_missing`（如 `ILLEGIBLE_SCAN`），与「D 层在已有多诊断时列全」叙事不一致；须基于 **真实** `ErrorEnvelope.details`，**禁止**伪造业务缺件。
- **Choice**：
  - 约定 **`details.etl_per_file_errors`**：`list[{ message, code?, file_id?, ... }]`，由 **编排层 / 宿主** 在聚合多文件失败时填入（与 ETL 单文件 `structured.etl_error` 可组合使用）。
  - **展开条件**：`len(etl_per_file_errors) >= 2` 且其中 **至少两条** 为有效子项（`dict` + 非空 `message`）；否则 **回退** 为原有 **单条** `hard_missing`（与既有测试兼容）。
  - **缺省 `hard_missing.code`**：`ETL_EXTRACT_FAILED` / 未知 ETL 码 / `ETL_VLM_TIMEOUT` → `ILLEGIBLE_SCAN`；`ETL_PAYLOAD_UNREADABLE` → `DOC_TYPE_UNKNOWN`。子项可显式 `code` 覆盖。
  - **首条** `hard_missing[0].details` 含完整 **`etl_per_file_errors`** 副本，便于只读 **`hard_missing[0]`** 的客户端仍见全量子诊断；后续项仅含该文件/索引相关字段。
- **Rationale**：多条款来自 **Envelope 已携带结构**，非规则层杜撰；与 **F-RSN-011/012**（成功路径列全）正交。
- **Impact**：`etl_error_mapping.py`；`audit_result_schema.json`、`error_codes.yaml`、`docs/api/openapi.yaml` 描述同步；`tests/reasoning/test_f_etl_009.py`。

## D-ETL-012

- **Context**：全量计划 **§4 M5 / F-ETL-012**：**执照**（及本期接线范围）**云 OCR 优先**，失败或空结果 **回退 VLM**；进程内 **OCR 缓存键**须含 **provider 与版本（及 endpoint）**，避免换地域/SDK 语义时误用旧缓存；与 **F-ETL-008**（`finalize_business_license_structured` / 期限字段）分工：**008** 管字段规范化与路由召回，**012** 管 **cloud_ocr 工厂 + bundle 分支 + 缓存命名空间**，避免双份实现同一 SDK 封装。
- **Choice**：
  - **M5 本期 extract 专项范围（接线）**：**营业执照**、**身份证**、**不动产权证**（与 `bundle._extract_by_route` 中 `get_cloud_ocr_client()` 非空且 `kind` 为 `image`/`pdf_page` 的分支一致）；扩展其它 `document_type` 须另开 D-xx 列清单。
  - **Stub / 未启用**：`SPECAUDIT_ALIYUN_OCR_ENABLED` 未开、缺 Key、或未安装 `alibabacloud-ocr-api20210707` → `get_cloud_ocr_client()` 为 `None`，执照路径走既有 **VLM**（与 F-ETL-010 网关一致），warnings 含 `aliyun_ocr_unavailable_fallback_vlm` 等。
  - **缓存 namespace**：`aliyun:ocr-api20210707:{ALIBABA_CLOUD_OCR_ENDPOINT 或默认 ocr-api.cn-hangzhou.aliyuncs.com}`；运维强制清缓存可加 **`SPECAUDIT_ALIYUN_OCR_CACHE_BUMP`**（非空即拼入 namespace）。**通用 OCR**（Route hint）与 **结构化 OCR**（extract）共用同一 namespace 格式，按 client 实例计算。
  - **与 F-ETL-008**：执照 structured 写入前仍经 **`finalize_business_license_structured`**（008）；012 **不**改 Reasoning 规则语义。
- **Rationale**：对齐 handoff 验收矩阵 C1～C3 与 `VLM_INTEGRATION.zh-CN.md` §7。
- **Impact**：`ocr_cache.py`、`cloud_ocr.py`、`aliyun_ocr.py`、`bundle.py`；`tests/etl/test_f_etl_012_cloud_ocr_cache.py`；**Topology Gate 证据**由 Integrator 在标 feature done 时补齐。

## D-WEB-005

- **Context**：全量计划 **§4 M6 / F-WEB-005**：`QualificationSubmission.files[]` 的 **`document_type_hint` / `source_hint`** 须经 **HTTP JSON** 与 **OpenClaw Skill JSON** 透传至 ETL（禁止静默忽略）；**安全**要求「公开 API 写 hint 须鉴权」与 **可选**「审核台 Top-3 + 一键确认」的 defer 口径须钉死。
- **Options**：
  - **A**：在 POV 单端点强制 API Key；
  - **B**：保持 **POV 与 F-WEB-001 一致**（本地/内网演示 **无鉴权**），hint 与请求体一并 **Pydantic 校验后原样进入** `build_qualification_submission_from_skill_documents` → `extract_qualification_bundle`；**公网或对外暴露**时由 **网关 / 反向代理 / 宿主** 实施鉴权，并另记运维 D-xx。
- **Choice**：**B**（实现层不引入第二套「忽略 hint」分支；**H3** 在 POV 下行为为 **接受**经校验的 hint，与「未鉴权即任意篡改」的缓解边界为 **网络信任域**，非应用内匿名公网）。
- **Rationale**：与现有 `POST /v1/audit/qualifications` 无认证模型一致；避免演示环境因缺 Key 无法测 hint；产品若收紧为 A，可单开 feature 加中间件。
- **Impact**：
  - **`SkillDocumentItem`**（`web.models` / `openclaw_skill.skill_request`）与 **`skill_submission_build.build_qualification_submission_from_skill_documents`**；未传 `source_hint` 时默认 **`json`**（标识来自 JSON 入口），与 zip 的 **`source_hint: zip`**（F-WEB-004）可区分来源。
  - **与 F-WEB-004 优先级**：**同一请求**仅 **multipart zip** 或 **application/json** 二选一；zip 内路径 hint 由 `zip_import` 生成；**纯 JSON** 仅以客户端 `documents[]` 为准，**不**与 zip 规则混排（无并列冲突）。
  - **「审核台 Top-3 + 一键确认」**：**本期 defer**（不实现 UI）；后续若做，仅影响**下一次提交**的 hint，**不**直接改写 Reasoning 真源（见全量计划 §3 M6）。
  - **OpenAPI / `openclaw_skill_surface.yaml`**：已与 per-file hint 字段对齐。

## D-INT-M4M6-001

- **Context**：Integrator 对 **规则保底 + 门禁缺件** 相关模块级 Feature 批次（约 **M0 / M4～M6**）做收口核对与回归登记。
- **Choice**：
  - **批次结论**：在 **排除 F-RSN-013** 的前提下，**`features.json` 中本批次相关条均为 `done`**，已标 done 者具备 **`topology_gate_evidence`**（`gate_decision`、`policy_version`、`decision_reason`、`reports/` 路径）；**OpenAPI** 与 **`qualification_submission`** 方向一致，**无阻塞契约冲突**（详见集成报告）。
  - **F-RSN-013（期4、P3）**：Integrator **选定** — **维持 `todo`**，**待产品书面签** `workspace/docs/门禁缺件全景愿景-分期与Feature.md` **§2 期4** 后再实施或再标 done；**未签前**不写入 Topology 证据、不按 WBS 大改代码。若产品决议 **并入 F-RSN-012** 或 **取消期4 范围**，则改为在 **`features.json` 标 `cancelled`**（或等价）并 **另记 D-xx** 说明合并/取消原因（**不**采用「无签即标 done」）。
- **Regression**（本机，与集成报告「Regression checklist」一致）：`python -m pytest tests/etl tests/reasoning tests/web -q` → **114 passed**，**2 skipped**。
- **对外交付**：若向前端或外部 Agent 发包，建议以 **`docs/api/`** 全文为 **API 包**（含 **`by-feature/`**、**`openapi.yaml`**、集成报告）。
- **Artifacts**：集成报告 **[`docs/api/INTEGRATION_REPORT_2026-03-30_M4-M6.md`](../docs/api/INTEGRATION_REPORT_2026-03-30_M4-M6.md)**（相对仓库根）；自 **`workspace/`** 打开本 log 时同一路径为 **`../docs/api/INTEGRATION_REPORT_2026-03-30_M4-M6.md`**（Overall result、Gate summary、Conflict list、Rollback、Merge order、待办）。
- **Impact**：无源码语义变更；后续 Integrator 若执行 **集成级 Topology Gate**（如 **F-SKL-*** tier），可另记 **D-INT-*** 并更新 **`reports/`** `run_id`。

## D-OPS-001

- **Context**：在 **Windows PowerShell** 下将 `scripts/inspect_bundle_from_zip.py` 的标准输出通过管道落盘（例如 `python ... 2>&1 | Out-File -Encoding utf8 reports\inspect-*.txt`）。
- **Options**：
  - 继续依赖管道 + `Out-File` / `>` 重定向；
  - 由脚本 **`--out PATH`** 在进程内 **`Path.write_text(..., encoding="utf-8")`** 写报告。
- **Choice**：**一律使用 `--out`** 生成含中文的 inspect 报告；**禁止**用 PowerShell 管道承接该脚本的 stdout 作为「正式归档」。
- **Rationale**：管道阶段会把 Python 输出的 **UTF-8 字节流**按 **控制台代码页**误解码为错误 Unicode，再写入 UTF-8，产生**不可逆乱码**（甚至出现私用区字符）；与「另存为 UTF-8」无关，**换编辑器编码无法修复**。
- **Impact**：
  - `inspect_bundle_from_zip.py` 已支持 **`--out` / `-o`**；`workspace/docs/端到端测试计划-M4M6收口后.md` **第 3 步**示例已改为 `--out`。
  - 历史误生成的 `reports/inspect-*.txt` 若已损坏，须 **重跑脚本覆盖**，不可视为真源。

## D-OPS-002

- **Context**：同一本机材料包 **`味之轩材料.zip`** 在 **同一 `serve_web` 进程**下，连续两次 **`POST /v1/audit/qualifications`（multipart）**，对照 **`audit_result.hard_missing`**。
- **Observation**：第一次为 **`MISSING_BUSINESS_LICENSE`**（`_primary_business_license` 未得到可校验的 `BusinessLicense`）；第二次为 **`MISSING_VALID_UNTIL`**（执照子路径已跑通，但 `valid_until` 硬缺失）。两次 **`audit_id` 不同**。
- **Choice**：在文档与验收口径中明确：**全量外呼 ETL（云 OCR / VLM 等）下，同一 zip 的 `hard_missing` / violations 可能因单次运行输出差异而变化**；**inspect 文本快照与某次 HTTP POST 不对照**，不等于「HTTP 与 CLI 两套实现不一致」。
- **Rationale**：`bundle_rules._primary_business_license` 依赖 **`BusinessLicense.model_validate(structured)`**；若某次抽取未产出可校验 structured，会先表现为缺照；若产出但 **`valid_until` 规则**未过，则表现为 **`MISSING_VALID_UNTIL`**。
- **Impact**：
  - **黄金对照**（inspect vs POST）宜：**同一次 `extract_qualification_bundle` 结果**上同时跑摘要与 Reasoning，或接受「多次 POST 区间」结论而非单点快照。
  - **证据路径**：首次 POST 响应 `reports/step4-http-味之轩.json`；复测 `reports/step4-http-味之轩-rerun.json`（2026-03-30）。

## D-WEB-006

- **Context**：POV 小工具 `frontend/` 需支持 **粗筛效率对照**（`audit_depth=p0_gate`）、**离线归档**（导出 JSON），以及 **多材料包串行处理**（人离开页签后回来查看结果），且不改变 OpenAPI 请求/响应 schema。
- **Choice**：
  - **单次**：保留原 `multipart` 主路径；增加 **本轮耗时**展示；**`audit_result` / `skill_error`** 均可 **下载 UTF-8 JSON**（包装字段含 `export_kind`、`file_name`、`duration_ms` 等，便于与 CLI 对照）。
  - **批量**：浏览器 **多选 `.zip`** → **串行** `POST`（每包共用当前表单合成的 `optional_context`）；结果 **表格** 展示摘要；每行可导出单包 JSON；全部完成后可 **合并导出**（`export_kind: specaudit-batch-audit-report`）。
  - **无**服务端任务队列：关页即丢进度（与 **D-WEB-005** POV 无鉴权、内网演示一致）。
- **Rationale**：最小实现满足「腾出手、回来收报告」；导出 JSON 比截屏更利于 Integrator 与 `inspect` / `post_audit_zip_http` 对齐。
- **Impact**：**`docs/api/frontend-integration.zh-CN.md` §6.8**、`GEMINI_FRONTEND_PROMPT.md`、`GEMINI_HANDOFF.md`、**`F-WEB-003.md`**、**`workspace/docs/端到端测试计划-M4M6收口后.md`** 第 4 步已交叉引用；后续改 UI 须同步 §6.8。

<!-- 后续架构选型（VLM 供应商、OpenClaw 版本）请追加 D-POV-00x -->
