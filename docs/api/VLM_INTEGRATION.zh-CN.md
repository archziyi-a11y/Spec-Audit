# 真实多文档 VLM / OCR 接入说明

本文说明如何在 SpecAudit 中启用 **OpenAI 兼容** 的视觉语言模型（VLM），对材料包内 **营业执照** 与 **非执照类文档**（身份证、租赁、财报等）做结构化抽取，并与现有 Reasoning 规则链对接。

**相关实现代码**：`src/specaudit/etl/vlm_openai.py`、`document_prompts.py`、`vlm_factory.py`、`bundle.py`；**混合架构（分类 + 云 OCR）** 见下文第 7 节及 `classifier_*.py`、`visual_routing.py`、`cloud_ocr.py`。

---

## 1. 架构概要

| 环节 | 说明 |
|------|------|
| **协议** | 调用 OpenAI 兼容的 `POST {base}/chat/completions`，请求中带 **vision**（`image_url` + base64）与 `response_format: { "type": "json_object" }`，便于使用官方 OpenAI、国内中转或自建兼容网关。 |
| **营业执照** | `extract_business_license` → `OpenAiVisionExtractor.extract_license_fields`；返回结果经 `coerce_business_license_dict` 剔除多余键后，再执行 `validate_business_license`。 |
| **多文档类型** | `OpenAiVisionExtractor.extract_document_structured(document_type, png, …)`；各类型提示词见 `document_prompts.py`，字段与 `bundle_rules` / §3.2.1 预期对齐（如身份证正反面、租赁承租人/期限、财报 `period_bucket`、交易链四流等）。 |
| **默认行为** | 未显式启用时仍使用 **`StubVlmExtractor`**（不访问外网），避免仅因环境变量中残留 `OPENAI_API_KEY` 就产生调用费用。 |
| **PDF** | `rasterize_for_vlm` 在 `kind=pdf_page` 时优先使用 **pypdfium2** 将 PDF **首页**栅格化为 PNG（需安装可选依赖，见下文）。 |

---

## 2. 环境变量

启用真实 VLM 时，**必须**同时设置开关与 API Key（见下表）。

| 变量 | 说明 |
|------|------|
| **`SPECAUDIT_VLM_ENABLED`** | 设为 `1`、`true`、`yes` 或 `on` 之一时，才启用真实 API；**仅配置 Key 而不启用本项不会**走外呼。 |
| **`SPECAUDIT_OPENAI_API_KEY`** 或 **`OPENAI_API_KEY`** | API Key。 |
| **`SPECAUDIT_OPENAI_BASE_URL`** | 可选。未设置时回退 **`SPECAUDIT_SILICONFLOW_BASE_URL`**，再默认 `https://api.openai.com/v1`。使用国内中转时改为对方提供的 Base URL（通常以 `/v1` 结尾）。 |
| **`SPECAUDIT_VLM_MODEL`** | 可选。默认 `gpt-4o-mini`；须选用支持 **vision** 的模型。 |
| **`SPECAUDIT_VLM_TIMEOUT_SECONDS`** | 可选。默认 `120`（秒）。 |

**材料包 ZIP 体积上限**（与 VLM 无关，但联调时常见）：见 `zip_import` 的 `SPECAUDIT_MAX_ARCHIVE_MB` / `SPECAUDIT_MAX_ARCHIVE_BYTES`。

---

## 3. 安装与运行

```bash
# 含 Web 与 PDF 首页栅格化（pypdfium2）
pip install -e ".[web,vlm]"
```

在启动 **uvicorn**（或等价进程）的 shell 中**先**导出/设置上述环境变量，再启动后端；**前端无需修改** — 仍通过 `POST /v1/audit/qualifications` 上传 zip 即可。

若在同一进程内修改了环境变量，可调用 `reset_vlm_extractor_cache()`（见 `vlm_factory.py`）或重启进程，使 VLM 客户端配置生效。

---

## 4. 代码入口（扩展与二次开发）

| 位置 | 说明 |
|------|------|
| `specaudit.etl.vlm_openai.OpenAiVisionExtractor` | HTTP 调用、JSON 解析、营业执照与 `extract_document_structured` 实现。 |
| `specaudit.etl.document_prompts` | 各 `document_type` 的系统提示词片段。 |
| `specaudit.etl.vlm_factory.get_vlm_extractor` | 按环境变量构造单例；`reset_vlm_extractor_cache` 用于测试或热重载场景。 |
| `specaudit.etl.bundle.extract_qualification_bundle` | 当注入的客户端非 `StubVlmExtractor` 且具备 `extract_document_structured` 时，对非 `business_license` 的 `document_type_hint` 走多文档抽取。 |

也可在代码中显式构造 `OpenAiVisionExtractor(api_key=..., base_url=..., model=...)`，并传入 `extract_qualification_bundle(..., vlm=...)` 做覆盖。

---

## 5. 限制与注意事项

| 项目 | 说明 |
|------|------|
| **Azure OpenAI** | 当前实现为「**单 Base URL + Bearer**」形态；若使用 Azure 的部署 URL、API 版本或 `api-key` 头，与标准 OpenAI 不完全一致，**需额外适配**（未在本仓库默认实现）。 |
| **xlsx / 非图像类** | 当前 `kind` 非 `image` / `pdf_page` 时无法走现有 vision 栅格化路径，会保留占位或说明性文案，**不会**调用多文档 VLM。 |
| **PDF** | 仅对 **首页**做栅格化；未安装 `pypdfium2`（未装 `[vlm]` 可选依赖）时，PDF 可能无法解码为 PNG。 |
| **路径与提示** | 抽取质量依赖 zip 内路径触发的 **`document_type_hint`**（见 `zip_import` 路径猜测）及图片清晰度；若分类错误或图像模糊，规则可能仍报错。 |
| **模型幻觉** | 结构化字段以模型输出为准，需通过提示词与模型选型降低幻觉；复杂材料可能仍需人工复核（`needs_manual_review`）。 |
| **费用与限流** | 材料包文件较多时，外呼次数与费用会上升；超时/429 等会映射为 `ETL_VLM_TIMEOUT` / `ETL_EXTRACT_FAILED` 等，见 `error_codes.yaml`。 |

---

## 6. 与文档索引的关系

- 业务与规则真源：`workspace/docs/计划书.md`、`workspace/contract_docs/rule_catalog.yaml`。
- HTTP 与前端展示：`docs/api/openapi.yaml`、`docs/api/frontend-integration.zh-CN.md`。
- 若调整某类文档的字段或提示，请同步更新 **`document_prompts.py`**，并在必要时在 `decisions_log.md` 中记录决策。

---

## 7. 混合架构：视觉路由（分类器）+ 垂直 OCR（推荐演进方向）

在「单模型端到端抽字段」之外，可采用 **两阶段** 流水线，兼顾 **乱序/乱命名 zip** 与 **国内卡证高精度**：

| 阶段 | 职责 | 推荐形态 |
|------|------|----------|
| **① 视觉路由** | 仅判断整页图像属于哪类 `document_type`（如营业执照、身份证、租赁合同），**不**承担细粒度键值抽取。 | 轻量、低成本、低延迟的 VLM（如 Gemini Flash、小参 vision 模型）；本仓库通过 **OpenAI 兼容** 接口接入，见 `OpenAiDocumentClassifier`。 |
| **② 深度解析** | 在类型确定后，调用 **阿里云 / 腾讯云** 等 **专项 OCR**（如营业执照识别）拉齐 18 位统一社会信用代码、法人等字段。 | 在 `StructuredOcrClient`（`cloud_ocr.py`）中实现各 `extract_*`，返回 `dict`；未实现时返回 `None`，**自动回退** 到现有 VLM 抽取。 |

### 7.1 与当前代码的衔接

- **`merge_target_type_with_visual_route`**（`visual_routing.py`）在 `bundle` 解析每个文件时，可选地 **合并**「路径 hint」与「轻量分类结果」：
  - 默认 **`fill_missing`**：仅当 zip 路径 **未** 给出 `document_type_hint` 时，才用视觉分类补类型（解决 `111.png`、深层目录等问题）。
  - **`override`**：在置信度高于阈值时，用视觉结果 **覆盖** 路径 hint（适合路径噪声极大的包）。
- **`get_cloud_ocr_client()`**（`cloud_ocr.py`）：当 **`SPECAUDIT_ALIYUN_OCR_ENABLED`** 为真、已配置 **`ALIBABA_CLOUD_ACCESS_KEY_ID` / `ALIBABA_CLOUD_ACCESS_KEY_SECRET`**、且已安装 **`alibabacloud-ocr-api20210707`** 时，返回 **`AliyunStructuredOcrClient`**；否则 **`None`**（**Stub / 未接线** 与既有单测默认一致）。`bundle._extract_by_route` 对 **执照**、**身份证**、**产权** 等分支：**云 OCR 优先** → 空结果或不可用则 **回退 VLM**（执照）或继续后续逻辑；warnings 含 `primary_extractor:aliyun_ocr` / `aliyun_ocr_*_fallback_vlm` 等，便于观测主路径。
- **进程内 OCR 缓存**（`ocr_cache.py`）：键含 **`namespace`** = **provider + API 版本 + endpoint**（阿里云实现为 `aliyun:ocr-api20210707:{ALIBABA_CLOUD_OCR_ENDPOINT 或默认 hangzhou}`），与 **payload 哈希**、**stage** 组合；换地域或需强制失效缓存时可设 **`SPECAUDIT_ALIYUN_OCR_CACHE_BUMP`**（任意非空字符串会拼入 namespace）。未传 `namespace` 的调用仍兼容旧键格式 `stage:sha256`。

### 7.2 环境变量（视觉路由）

除第 2 节 VLM 变量外，可单独配置 **分类器**（可与抽取共用同一兼容网关，但建议使用 **更小模型** 以降本）：

| 变量 | 说明 |
|------|------|
| **`SPECAUDIT_VISUAL_ROUTING_ENABLED`** | 为真时启用「路径 hint + 分类器」合并逻辑（仍需下方分类器开关与 Key）。 |
| **`SPECAUDIT_CLASSIFIER_ENABLED`** | 为真且存在 API Key 时使用 `OpenAiDocumentClassifier`；否则分类步骤为 Stub（不改变 hint）。 |
| **`SPECAUDIT_CLASSIFIER_OPENAI_API_KEY`** | 可选；不填则回退 `SPECAUDIT_OPENAI_API_KEY` / `OPENAI_API_KEY`。 |
| **`SPECAUDIT_CLASSIFIER_OPENAI_BASE_URL`** | 可选；不填则回退 `SPECAUDIT_OPENAI_BASE_URL` 或官方默认。 |
| **`SPECAUDIT_CLASSIFIER_MODEL`** | 默认 `gpt-4o-mini`；可改为中转提供的 **Flash / mini** 模型名。 |
| **`SPECAUDIT_CLASSIFIER_MODE`** | `fill_missing`（默认）或 `override`，见上文。 |
| **`SPECAUDIT_CLASSIFIER_MIN_CONFIDENCE`** | 默认 `0.5`；低于此值的视觉结果在 `override` 模式下不覆盖路径。 |
| **`SPECAUDIT_CLASSIFIER_TIMEOUT_SECONDS`** | 默认 `60`。 |

进程内缓存：`get_document_classifier()` / `reset_document_classifier_cache()`（`classifier_factory.py`）。

### 7.3 限制说明

- 分类与抽取若 **各调一次 vision**，会产生 **两次** 图像外呼（当前实现未合并为单次请求）；后续可优化为「一次响应多段」或缓存 PNG。
- **云 OCR** 未接线前，阶段 ② 仍完全依赖第 1～5 节的 VLM 路径。
- **Gemini**：若通过 **OpenAI 兼容代理** 暴露 `chat/completions`，可将 `SPECAUDIT_CLASSIFIER_*_BASE_URL` / `MODEL` 指向该代理，无需改 Python 业务代码。

---

## 8. 硅基流动（SiliconFlow）与 MiniMax 示例

以下示例使用 **OpenAI 兼容** `chat/completions`；**请勿**将真实 Key 写入仓库或文档。

```bash
# 启用真实 VLM（须同时有 Key）
export SPECAUDIT_VLM_ENABLED=1
export SPECAUDIT_OPENAI_API_KEY="<YOUR_KEY_PLACEHOLDER>"

# 硅基流动网关（二选一：显式 OpenAI 变量 或 专用别名）
export SPECAUDIT_OPENAI_BASE_URL="https://api.siliconflow.cn/v1"
# 或：export SPECAUDIT_SILICONFLOW_BASE_URL="https://api.siliconflow.cn/v1"

# 模型 ID 以控制台为准；以下为文档化目标名称（vision 能力以平台为准）
export SPECAUDIT_VLM_MODEL="MiniMaxAI/MiniMax-M2.5"
```

**分类器**可与抽取共用同一网关，但建议使用 **更小 / 更便宜** 的 vision 模型以降本：

```bash
export SPECAUDIT_VISUAL_ROUTING_ENABLED=1
export SPECAUDIT_CLASSIFIER_ENABLED=1
export SPECAUDIT_CLASSIFIER_OPENAI_API_KEY="<YOUR_KEY_PLACEHOLDER>"
# 不设置 CLASSIFIER 专用 Base 时，顺序回退：SPECAUDIT_OPENAI_BASE_URL → SPECAUDIT_SILICONFLOW_BASE_URL
export SPECAUDIT_CLASSIFIER_MODEL="Pro/Qwen2.5-VL-7B-Instruct"
```

**真机联调单测**：仓库内带有 `@pytest.mark.siliconflow` 的用例 **默认跳过**；仅在显式执行 `pytest -m siliconflow` 时收集运行（仍需本机有效凭据与环境变量）。详见 `decisions_log` **D-ETL-010-M1**。
