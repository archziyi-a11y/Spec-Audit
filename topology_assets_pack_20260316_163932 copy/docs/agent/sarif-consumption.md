# Topology Gate SARIF 消费闭环（Agent）

## 目标

验证 `reports/topology-gate.sarif` 在目标平台可被消费，并可在 PR 或安全页面看到可读告警。

## 最小步骤

1. 生成产物：

```powershell
python -m src.topology_gate plan_tree.json --format json --output reports/topology-gate-result.json --sarif-output reports/topology-gate.sarif
```

2. 上传 SARIF（GitHub 示例）：

```yaml
- name: Upload SARIF
  uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: reports/topology-gate.sarif
```

3. 验证消费结果：
   - PR Security 或 Code scanning 中出现 `topology/*` 规则告警。
   - 告警包含 `ruleId`、`level`、`fingerprint`。

## 证据模板（当前仓库若无法直接 PR）

- 仓库/分支：
- 提交 SHA：
- SARIF 上传步骤日志：
- 平台告警页面链接或截图路径：
- 样例告警：
  - `ruleId`:
  - `level`:
  - `fingerprint`:
- 结论：`pass` / `blocked` / `need_followup`
