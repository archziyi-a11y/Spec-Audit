# SpecAudit 前端（POV 小工具）

与 `docs/api/GEMINI_FRONTEND_PROMPT.md` 对齐：Vite + React + TypeScript。

**面向客户的使用说明（各选项含义、严格/宽松实际效果）**：**[README.zh-CN.md](./README.zh-CN.md)**。

## 开发

```bash
cd frontend
npm install
npm run dev
```

默认开发服务器为 **http://localhost:5173**（与后端 CORS 白名单一致）。也可使用端口 **3000**。

## 环境变量

- 复制 `.env.example` 为 `.env`（或直接使用已提交的 `.env`）
- `VITE_API_BASE`：API 根地址，默认 `http://127.0.0.1:8000`

## 后端

另开终端，在仓库根目录：

```bash
uvicorn specaudit.web.app:app --reload --host 127.0.0.1 --port 8000
```

## 构建

```bash
npm run build
```
