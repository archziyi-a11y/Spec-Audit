# F-WEB-004 — 味之轩 M4（web）：zip 路径 hint

## Summary

扩展 **`zip_import._guess_document_type_hint`**（及关联逻辑），使 **味之轩 `workspace/data`** 目录命名与 **hint** 对齐，减少 Route 前 **unknown**。

## Contract

- `qualification_submission.schema.json`

## Test Plan

- `pytest tests/web/test_zip_import.py`
- `pytest tests/web/**`

## 交付记录（实现轮）

**真源**：`workspace/docs/味之轩ETL全链路验收与迭代计划.md` §4 **M4**（zip 路径 → hint）。

### 实现要点

- **`_guess_document_type_hint`**：扩展味之轩典型目录/文件名中文关键词（如 **`法人及实控人`**、**`营业场所`**、**`利润表` / `资产负债表`**、**`开票截图`**、**`全业务链条`**、**`物流签到码`** 等），使 `document_type_hint` 与材料包结构更一致。
- **税务优先级**：**`完税证明`** 在 **文件名** 上优先命中 **`tax_payment_certificate`**，避免落在「纳税申报表及完税证明」目录下时被误判为 **`tax_return`**。
- **`_should_ignore_path`**：解压收集时跳过 **`.DS_Store`**、**`Thumbs.db`**、**`desktop.ini`**、**`__MACOSX/**`**，避免元数据文件进入 `submission` 并抬高 **`unknown`**。

### 测试证据（本地）

- `pytest tests/web/test_zip_import.py`：**2 passed**
- `pytest tests/web`：**6 passed**

### 验收命令

```bash
python -m pytest tests/web/test_zip_import.py -q
python -m pytest tests/web -q
```

---

**未覆盖其他 Feature；合并由 Integrator 负责。**
