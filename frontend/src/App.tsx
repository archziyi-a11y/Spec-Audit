import { useState, type FormEvent } from 'react';
import './App.css';

// === API 契约类型定义 (对齐 openapi.yaml) ===
interface HardMissingItem {
  code: string;
  message: string;
  field?: string;
  details?: Record<string, unknown>;
}

interface RuleViolationItem {
  rule_id: string;
  message: string;
  severity: 'error' | 'warning' | 'info';
}

interface AuditResult {
  audit_id: string;
  verdict: 'pass' | 'fail' | 'needs_manual_review';
  checked_at: string;
  summary_for_operator?: string;
  hard_missing?: HardMissingItem[];
  rule_violations?: RuleViolationItem[];
  evidence_refs?: string[];
}

interface SkillError {
  code: string;
  message: string;
  details?: Record<string, unknown>;
}

interface ApiResponse {
  audit_result?: AuditResult;
  skill_error?: SkillError;
}

export default function App() {
  const [file, setFile] = useState<File | null>(null);
  const [contextStr, setContextStr] = useState<string>(
    '{\n  "four_flows_strictness": "strict"\n}',
  );
  const [loading, setLoading] = useState<boolean>(false);

  const [auditResult, setAuditResult] = useState<AuditResult | null>(null);
  const [skillError, setSkillError] = useState<SkillError | null>(null);
  const [sysError, setSysError] = useState<string>('');

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!file) {
      setSysError('请选择一个 ZIP 材料包');
      return;
    }

    setLoading(true);
    setAuditResult(null);
    setSkillError(null);
    setSysError('');

    const formData = new FormData();
    formData.append('archive', file);

    if (contextStr.trim()) {
      try {
        JSON.parse(contextStr);
        formData.append('optional_context', contextStr);
      } catch {
        setSysError('可选上下文必须是合法的 JSON 字符串');
        setLoading(false);
        return;
      }
    }

    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), 65000);

    try {
      const baseUrl = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000';
      const response = await fetch(`${baseUrl}/v1/audit/qualifications`, {
        method: 'POST',
        body: formData,
        signal: controller.signal,
      });

      const data = (await response.json()) as ApiResponse;

      if (data.skill_error) {
        setSkillError(data.skill_error);
      } else if (data.audit_result) {
        setAuditResult(data.audit_result);
      } else {
        setSysError('请求成功，但响应格式不符合 OpenAPI 声明');
      }
    } catch (error: unknown) {
      if (error instanceof Error && error.name === 'AbortError') {
        setSysError(
          '请求超时（已超过 60 秒）。材料解析与推理可能需要较长时间，请稍后重试。',
        );
      } else if (error instanceof Error) {
        setSysError(`请求异常: ${error.message}`);
      } else {
        setSysError('请求异常');
      }
    } finally {
      window.clearTimeout(timeoutId);
      setLoading(false);
    }
  };

  const getVerdictStyle = (verdict: string) => {
    switch (verdict) {
      case 'pass':
        return 'verdict-pass';
      case 'fail':
        return 'verdict-fail';
      case 'needs_manual_review':
        return 'verdict-manual';
      default:
        return '';
    }
  };

  return (
    <div className="app-container">
      <header>
        <h1>资质审核工具</h1>
        <p className="subtitle">基于 SpecAudit 规范与大模型推理驱动</p>
      </header>

      <main className="main-content">
        <section className="form-section">
          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label htmlFor="archive">1. 选择材料包 (.zip)</label>
              <input
                type="file"
                id="archive"
                accept=".zip"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
              <p className="help-text">
                须与 workspace/data 下的材料包结构保持一致
              </p>
            </div>

            <div className="form-group">
              <label htmlFor="optional_context">2. 可选上下文 (JSON 格式)</label>
              <textarea
                id="optional_context"
                rows={4}
                value={contextStr}
                onChange={(e) => setContextStr(e.target.value)}
                placeholder='{"four_flows_strictness": "strict"}'
              />
            </div>

            <button type="submit" disabled={loading} className="submit-btn">
              {loading ? '审核进行中，请耐心等待 (≥60s)...' : '提交审核'}
            </button>
          </form>
        </section>

        <section className="result-section">
          {sysError && (
            <div className="alert alert-error">
              <strong>系统级错误：</strong> {sysError}
            </div>
          )}

          {skillError && (
            <div className="alert alert-error">
              <h3>流程调度错误 (Skill Error)</h3>
              <p>
                <strong>Code:</strong> {skillError.code}
              </p>
              <p>
                <strong>Message:</strong> {skillError.message}
              </p>
              {skillError.details && (
                <details>
                  <summary>技术明细</summary>
                  <pre>{JSON.stringify(skillError.details, null, 2)}</pre>
                </details>
              )}
            </div>
          )}

          {auditResult && (
            <div className="audit-result-card">
              <div
                className={`verdict-banner ${getVerdictStyle(auditResult.verdict)}`}
              >
                <h2>审核结论: {auditResult.verdict.toUpperCase()}</h2>
                <span className="audit-id">ID: {auditResult.audit_id}</span>
              </div>

              {auditResult.summary_for_operator && (
                <div className="summary-box">
                  <strong>运营摘要：</strong>
                  <p>{auditResult.summary_for_operator}</p>
                </div>
              )}

              {auditResult.hard_missing && auditResult.hard_missing.length > 0 && (
                <div className="details-box">
                  <h3>缺失材料 / 解析失败 (Hard Missing)</h3>
                  <ul>
                    {auditResult.hard_missing.map((item, idx) => (
                      <li key={idx}>
                        <strong>[{item.code}]</strong> {item.message}
                        {item.field && (
                          <span className="tag">{item.field}</span>
                        )}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {auditResult.rule_violations &&
                auditResult.rule_violations.length > 0 && (
                  <div className="details-box">
                    <h3>规则违背项 (Rule Violations)</h3>
                    <table className="violations-table">
                      <thead>
                        <tr>
                          <th>规则 ID</th>
                          <th>严重度</th>
                          <th>说明</th>
                        </tr>
                      </thead>
                      <tbody>
                        {auditResult.rule_violations.map((rule, idx) => (
                          <tr key={idx} className={`severity-${rule.severity}`}>
                            <td>{rule.rule_id}</td>
                            <td>
                              <span className={`badge ${rule.severity}`}>
                                {rule.severity}
                              </span>
                            </td>
                            <td>{rule.message}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
