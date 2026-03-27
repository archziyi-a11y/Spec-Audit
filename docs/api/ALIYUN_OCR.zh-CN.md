# 阿里云文字识别 OCR（ocr-api）接入备忘

本文档说明如何在本地调用 **营业执照 / 身份证 / 不动产权证** 三个接口，与官方文档一致；**请勿**将 AccessKey 写入仓库或提交到 Git。

## 官方文档（真源）

| 能力 | API | 帮助文档 |
|------|-----|----------|
| 营业执照 | `RecognizeBusinessLicense` | [链接](https://help.aliyun.com/zh/ocr/developer-reference/api-ocr-api-2021-07-07-recognizebusinesslicense) |
| 身份证 | `RecognizeIdcard` | [链接](https://help.aliyun.com/zh/ocr/developer-reference/api-ocr-api-2021-07-07-recognizeidcard) |
| 不动产权证 | `RecognizeEstateCertification` | [链接](https://help.aliyun.com/zh/ocr/developer-reference/api-ocr-api-2021-07-07-recognizeestatecertification) |

OpenAPI 调试与自动生成代码：[api.aliyun.com](https://api.aliyun.com/) 搜索对应 Action 名。

## Python SDK

```bash
pip install alibabacloud-ocr-api20210707 alibabacloud-tea-openapi alibabacloud-tea-util
```

包名：`alibabacloud-ocr-api20210707`（对应 API 版本 **2021-07-07**）。

## 鉴权与端点

- 使用 **AccessKey ID + Secret**（或 STS），在代码中通过 `Config` 传入。
- 地域端点（常见）：**`ocr-api.cn-hangzhou.aliyuncs.com`**（可通过环境变量 `ALIBABA_CLOUD_OCR_ENDPOINT` 覆盖）。
- RAM 子账号需具备 OCR 调用权限，例如系统策略 **`AliyunOCRFullAccess`**（以控制台最新策略名为准）。

## 请求方式

- **`Url`**：公网可访问的图片 URL（文档示例常用阿里云 CDN 图链）。
- **`body`**：图片二进制；HTTP 调用为 **POST body** 上传。使用官方 Python SDK 时，若遇 `illegalImageContent` / *image content is missing*，请核对 SDK 版本，或改用 **Url**，或参考 [OpenAPI Explorer](https://api.aliyun.com/) 生成的示例。

## 密钥放哪里（本地文件）

仓库根目录提供 **`env.aliyun.example`**：仅含变量名与说明，**不要**把真 Key 写进该文件。

1. 复制一份为 **`SpecAudit/.env`** 或 **`SpecAudit/env.aliyun`**，在文件中填写 `ALIBABA_CLOUD_ACCESS_KEY_ID` / `ALIBABA_CLOUD_ACCESS_KEY_SECRET`。
2. **`.env` 与 `env.aliyun` 均已列入 `.gitignore`**，不会进入 Git；若曾误提交含密钥的文件，请轮换 Key 并从历史中移除。

`scripts/test_aliyun_ocr.py` 会依次尝试加载 `.env` 与 `env.aliyun`（不覆盖已在终端里设置的环境变量）。

若不想用文件，仍可在终端里用 `set` / `export` 设置同名环境变量（与脚本一致）。

## 仓库内联调脚本

- **`scripts/test_aliyun_ocr.py`**：使用官方示例 **Url** 测营业执照、身份证（不动产权证需 `ALIBABA_ESTATE_TEST_URL`）。启动时会自动加载根目录 **`.env` / `env.aliyun`**。
- **`scripts/test_aliyun_ocr_data.py`**：扫描 **`workspace/data`** 下资料包中的图片，自动各选一张 **营业执照**、**身份证**（路径/文件名含关键词），用 **图片二进制** 调用 OCR；可选 `--root`。两脚本均会加载 **`.env` / `env.aliyun`**（不覆盖已设置的环境变量）。

`test_aliyun_ocr.py` 默认用文档 **示例 Url** 测营业执照与身份证；不动产权证需 `ALIBABA_ESTATE_TEST_URL`，且版式须匹配，否则可能 `unmatchedImageType`。

```text
set ALIBABA_CLOUD_ACCESS_KEY_ID=你的AK
set ALIBABA_CLOUD_ACCESS_KEY_SECRET=你的SK
python scripts/test_aliyun_ocr.py
```

（Linux/macOS 使用 `export`。）

## 与 ETL 主链路（bundle）集成

安装：`pip install -e ".[aliyun-ocr]"`（或手动安装 `alibabacloud-ocr-api20210707` 等）。

| 变量 | 说明 |
|------|------|
| **`SPECAUDIT_ALIYUN_OCR_ENABLED`** | 为真时，在 **营业执照 / 身份证 / 不动产权证（property_rights）** 三类上 **优先** 调用阿里云专项接口；失败或校验不通过时 **自动回退** 原 VLM / Stub 路径。 |
| **`ALIBABA_CLOUD_ACCESS_KEY_ID`** / **`ALIBABA_CLOUD_ACCESS_KEY_SECRET`** | 与脚本测试相同。 |
| **`ALIBABA_CLOUD_OCR_ENDPOINT`** | 可选，默认 `ocr-api.cn-hangzhou.aliyuncs.com`。 |

`extract_qualification_bundle` 成功时，`warnings` 中可能含 `primary_extractor:aliyun_ocr`。

## 安全提醒

AccessKey 泄露后应立即在阿里云控制台 **禁用并轮换** 密钥，并检查账单与调用日志。
