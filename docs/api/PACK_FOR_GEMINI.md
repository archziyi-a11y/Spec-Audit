# 发给 Gemini 的打包说明

## 一键生成 zip（推荐）

在仓库**根目录**执行：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/package_gemini_handoff.ps1
```

产出：**`dist/gemini-handoff.zip`**（`dist/` 已在 `.gitignore` 中，不提交）。

将该 zip **上传**到 Gemini（或解压后整体作为附件/上下文），并优先阅读包内 **`README_PACK.txt`**（与 **`GEMINI_HANDOFF.md` §3** 清单一致）。

## 包内包含

| 路径 | 说明 |
|------|------|
| `openapi.yaml` | HTTP 契约 |
| `GEMINI_HANDOFF.md` | 演示范围、禁令、Architect 决策 |
| `GEMINI_FRONTEND_PROMPT.md` | **前端**：`frontend/`、技术栈、超时、CORS、可复制首条消息 |
| `frontend-integration.zh-CN.md` | UI/流程建议 |
| `FEATURE_UNIT_PROMPT.md` | API 文档多 Agent 协作说明（可选读） |
| `README.md` | `docs/api` 目录索引 |
| `examples/*.json` | 示例响应/请求 |
| `by-feature/*.md` | 按 Feature 的补充说明 |

**未包含**（需单独附带时）：`workspace/docs/计划书.md`、`workspace/contract_docs/` 全文。

## 仅做前端时

除上述 zip 外，**务必**让 Gemini **先读**包内 **`GEMINI_FRONTEND_PROMPT.md`**。

仓库内已实现 **`frontend/`**（Vite + React + TS）：开发前在 `frontend/` 执行 `copy .env.example .env`（PowerShell：`Copy-Item .env.example .env`），再 `npm install` / `npm run dev`。详见 **`frontend/README.md`**。
