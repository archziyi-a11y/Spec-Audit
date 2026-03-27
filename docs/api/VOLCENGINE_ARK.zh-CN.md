# 火山引擎方舟（Volcengine Ark）VLM 接入说明

SpecAudit 内与 OpenAI 兼容的 Vision 调用路径见 `src/specaudit/etl/vlm_openai.py`：`OpenAiVisionExtractor` 通过 `base_url` + `/chat/completions` 与 `Authorization: Bearer <API Key>` 即可对接方舟，无需单独 SDK。

## 官方文档

- [对话(Chat) API](https://www.volcengine.com/docs/82379/1174746)
- [图片理解](https://www.volcengine.com/docs/82379/1362931)
- [API 列表](https://www.volcengine.com/docs/82379/1511946)

## 典型配置

| 项 | 说明 |
| --- | --- |
| Base URL | `https://ark.cn-beijing.volces.com/api/v3`（具体以控制台/文档为准） |
| 路径 | `POST .../chat/completions` |
| 鉴权 | `Authorization: Bearer <API Key>` |
| `model` 字段 | 须填控制台为模型创建的 **推理接入点 ID**（通常 `ep-` 开头），**不能**直接填官网展示的模型名（否则会返回 `InvalidEndpointOrModel.NotFound`）。 |

在方舟控制台创建接入点并选择多模态模型（如 Doubao 1.5 Vision）后，将返回的接入点 ID 写入 `VOLCENGINE_ARK_MODEL` 或 `SPECAUDIT_VLM_MODEL`。

## 连通性测试

仓库根目录：

```bash
python scripts/test_volcengine_ark.py
```

从 `env.volcengine.example` 复制为 `env.volcengine` 并填写 `VOLCENGINE_ARK_API_KEY`，或设置环境变量 `VOLCENGINE_ARK_API_KEY` / `ARK_API_KEY`。

## 与 extract 流程对接

在环境变量中设置（示例）：

- `SPECAUDIT_OPENAI_API_KEY` = 方舟 API Key  
- `SPECAUDIT_OPENAI_BASE_URL` = `https://ark.cn-beijing.volces.com/api/v3`  
- `SPECAUDIT_VLM_MODEL` = 控制台中的模型 ID 或推理接入点 ID（如 `doubao-1.5-vision-lite-250315`）

具体变量名以 `vlm_factory.py` 为准。
