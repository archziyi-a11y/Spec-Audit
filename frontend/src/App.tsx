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

/** 大 zip：解压 + 云 OCR/VLM + 推理常超过 1 分钟；与 CLI/httpx 长超时对齐 */
const AUDIT_REQUEST_TIMEOUT_MS = 600_000;

/** 与 `optional_context.audit_depth` 对齐 */
type AuditDepth = 'p0_gate' | 'p1_full';

/** 与 `optional_context.four_flows_strictness` 对齐 */
type FourFlowsStrictness = 'strict' | 'lenient' | 'observe';

type BatchRowStatus = 'pending' | 'running' | 'done' | 'error';

interface BatchRow {
  id: string;
  fileName: string;
  status: BatchRowStatus;
  durationMs?: number;
  httpStatus?: number;
  payload?: ApiResponse;
  clientError?: string;
}

const AUDIT_DEPTH_OPTIONS: { value: AuditDepth; label: string }[] = [
  { value: 'p1_full', label: '完整审核（默认）' },
  { value: 'p0_gate', label: '仅门禁（硬缺失优先）' },
];

const FOUR_FLOWS_OPTIONS: { value: FourFlowsStrictness; label: string }[] = [
  { value: 'strict', label: '严格（推荐）' },
  { value: 'lenient', label: '宽松' },
  { value: 'observe', label: '仅记录' },
];

function buildOptionalContext(
  auditDepth: AuditDepth,
  fourFlows: FourFlowsStrictness,
  auditAsOfDate: string,
  extraJson: string,
): string {
  let extra: Record<string, unknown> = {};
  const trimmedJson = extraJson.trim();
  if (trimmedJson) {
    extra = JSON.parse(trimmedJson) as Record<string, unknown>;
  }
  const merged: Record<string, unknown> = { ...extra };
  const d = auditAsOfDate.trim();
  if (d) {
    merged.audit_as_of_date = d;
  }
  return JSON.stringify(
    {
      ...merged,
      audit_depth: auditDepth,
      four_flows_strictness: fourFlows,
    },
    null,
    2,
  );
}

function getBaseUrl(): string {
  return import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000';
}

async function postQualificationsArchive(
  file: File,
  optionalContextPayload: string,
  signal: AbortSignal,
): Promise<{ httpStatus: number; data: ApiResponse }> {
  const formData = new FormData();
  formData.append('archive', file);
  formData.append('optional_context', optionalContextPayload);
  const response = await fetch(
    `${getBaseUrl()}/v1/audit/qualifications`,
    {
      method: 'POST',
      body: formData,
      signal,
    },
  );
  const data = (await response.json()) as ApiResponse;
  return { httpStatus: response.status, data };
}

function safeDownloadBasename(fileName: string): string {
  const base = fileName.replace(/[/\\:*?"<>|]/g, '_').trim() || 'report';
  return base.endsWith('.zip') ? base.slice(0, -4) : base;
}

function triggerDownloadJson(filename: string, obj: unknown): void {
  const blob = new Blob([JSON.stringify(obj, null, 2)], {
    type: 'application/json;charset=utf-8',
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function summarizeRow(r: BatchRow): string {
  if (r.status === 'pending') return '—';
  if (r.status === 'running') return '…';
  if (r.status === 'error') return r.clientError || '请求失败';
  if (r.status === 'done' && r.httpStatus !== 200) {
    return r.clientError || `HTTP ${r.httpStatus}`;
  }
  const p = r.payload;
  if (!p) return '—';
  if (p.skill_error) return `错误 ${p.skill_error.code}`;
  if (p.audit_result) {
    const ar = p.audit_result;
    const hm = ar.hard_missing?.length ?? 0;
    return `${ar.verdict} · 硬缺失 ${hm} 条`;
  }
  return '未知响应';
}

export default function App() {
  const [file, setFile] = useState<File | null>(null);
  const [auditDepth, setAuditDepth] = useState<AuditDepth>('p1_full');
  const [fourFlowsStrictness, setFourFlowsStrictness] =
    useState<FourFlowsStrictness>('strict');
  const [auditAsOfDate, setAuditAsOfDate] = useState<string>('');
  const [extraContextStr, setExtraContextStr] = useState<string>('{}');
  const [loading, setLoading] = useState<boolean>(false);

  const [auditResult, setAuditResult] = useState<AuditResult | null>(null);
  const [skillError, setSkillError] = useState<SkillError | null>(null);
  const [sysError, setSysError] = useState<string>('');
  /** 本次成功返回所用的审核深度（用于粗筛 vs 全量展示说明） */
  const [submittedAuditDepth, setSubmittedAuditDepth] =
    useState<AuditDepth | null>(null);
  const [lastRequestDurationMs, setLastRequestDurationMs] = useState<
    number | null
  >(null);

  const [batchFiles, setBatchFiles] = useState<File[]>([]);
  const [batchRows, setBatchRows] = useState<BatchRow[] | null>(null);
  const [batchRunning, setBatchRunning] = useState(false);

  const tryBuildOptionalContext = (): string | null => {
    try {
      return buildOptionalContext(
        auditDepth,
        fourFlowsStrictness,
        auditAsOfDate,
        extraContextStr,
      );
    } catch {
      return null;
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!file) {
      setSysError('请选择一个 ZIP 材料包');
      return;
    }

    const optionalContextPayload = tryBuildOptionalContext();
    if (optionalContextPayload === null) {
      setSysError(
        '「高级 JSON」须为合法 JSON 对象；若不用高级项，可保持为 {}',
      );
      return;
    }

    setLoading(true);
    setAuditResult(null);
    setSkillError(null);
    setSysError('');
    setSubmittedAuditDepth(null);
    setLastRequestDurationMs(null);

    const controller = new AbortController();
    const timeoutId = window.setTimeout(
      () => controller.abort(),
      AUDIT_REQUEST_TIMEOUT_MS,
    );

    const started = performance.now();
    try {
      const { httpStatus, data } = await postQualificationsArchive(
        file,
        optionalContextPayload,
        controller.signal,
      );

      if (httpStatus !== 200) {
        setSysError(`HTTP ${httpStatus}：服务端未返回 200`);
        setSkillError(
          data.skill_error ?? {
            code: 'HTTP_ERROR',
            message: `状态码 ${httpStatus}`,
          },
        );
        setSubmittedAuditDepth(auditDepth);
        return;
      }

      if (data.skill_error) {
        setSkillError(data.skill_error);
        setSubmittedAuditDepth(auditDepth);
      } else if (data.audit_result) {
        setAuditResult(data.audit_result);
        setSubmittedAuditDepth(auditDepth);
      } else {
        setSysError('请求成功，但响应格式不符合 OpenAPI 声明');
      }
    } catch (error: unknown) {
      if (error instanceof Error && error.name === 'AbortError') {
        const minutes = Math.round(AUDIT_REQUEST_TIMEOUT_MS / 60_000);
        setSysError(
          `请求超时（已超过 ${minutes} 分钟）。材料解析与推理可能需要较长时间，可缩小 zip 或稍后重试。`,
        );
      } else if (error instanceof Error) {
        setSysError(`请求异常: ${error.message}`);
      } else {
        setSysError('请求异常');
      }
    } finally {
      window.clearTimeout(timeoutId);
      setLastRequestDurationMs(Math.round(performance.now() - started));
      setLoading(false);
    }
  };

  const handleBatchFilesChange = (list: FileList | null) => {
    if (!list?.length) {
      setBatchFiles([]);
      return;
    }
    setBatchFiles(Array.from(list).filter((f) => f.name.toLowerCase().endsWith('.zip')));
  };

  const handleBatchStart = async () => {
    if (batchFiles.length < 1) {
      setSysError('请先在「批量材料包」中选择至少一个 .zip。');
      return;
    }
    const optionalContextPayload = tryBuildOptionalContext();
    if (optionalContextPayload === null) {
      setSysError(
        '「高级 JSON」须为合法 JSON 对象；若不用高级项，可保持为 {}',
      );
      return;
    }

    setSysError('');
    const runId = `${Date.now()}`;
    const rows: BatchRow[] = batchFiles.map((f, i) => ({
      id: `${runId}-${i}`,
      fileName: f.name,
      status: 'pending' as const,
    }));
    setBatchRows(rows);
    setBatchRunning(true);

    for (let i = 0; i < batchFiles.length; i++) {
      const f = batchFiles[i];
      setBatchRows((prev) =>
        (prev ?? []).map((r, idx) =>
          idx === i ? { ...r, status: 'running' } : r,
        ),
      );

      const controller = new AbortController();
      const timeoutId = window.setTimeout(
        () => controller.abort(),
        AUDIT_REQUEST_TIMEOUT_MS,
      );
      const started = performance.now();
      try {
        const { httpStatus, data } = await postQualificationsArchive(
          f,
          optionalContextPayload,
          controller.signal,
        );
        const durationMs = Math.round(performance.now() - started);
        setBatchRows((prev) =>
          (prev ?? []).map((r, idx) =>
            idx === i
              ? {
                  ...r,
                  status: 'done' as const,
                  httpStatus,
                  durationMs,
                  payload: data,
                  clientError:
                    httpStatus !== 200
                      ? `HTTP ${httpStatus}`
                      : undefined,
                }
              : r,
          ),
        );
      } catch (err: unknown) {
        const durationMs = Math.round(performance.now() - started);
        let msg = '未知错误';
        if (err instanceof Error && err.name === 'AbortError') {
          const minutes = Math.round(AUDIT_REQUEST_TIMEOUT_MS / 60_000);
          msg = `超时（>${minutes} 分钟）`;
        } else if (err instanceof Error) {
          msg = err.message;
        }
        setBatchRows((prev) =>
          (prev ?? []).map((r, idx) =>
            idx === i
              ? {
                  ...r,
                  status: 'error' as const,
                  durationMs,
                  clientError: msg,
                }
              : r,
          ),
        );
      } finally {
        window.clearTimeout(timeoutId);
      }
    }

    setBatchRunning(false);
  };

  const exportBatchRowJson = (r: BatchRow) => {
    if (r.status !== 'done' || !r.payload) return;
    const name = safeDownloadBasename(r.fileName);
    triggerDownloadJson(`audit-${name}.json`, {
      export_kind: 'specaudit-single-audit-response',
      file_name: r.fileName,
      duration_ms: r.durationMs,
      http_status: r.httpStatus,
      response: r.payload,
    });
  };

  const exportBatchMergedJson = () => {
    if (!batchRows?.length) return;
    const items = batchRows
      .filter((r) => r.status === 'done' && r.payload)
      .map((r) => ({
        file_name: r.fileName,
        duration_ms: r.durationMs,
        http_status: r.httpStatus,
        response: r.payload,
      }));
    if (!items.length) return;
    triggerDownloadJson(
      `audit-batch-${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.json`,
      {
        export_kind: 'specaudit-batch-audit-report',
        exported_at: new Date().toISOString(),
        audit_depth: auditDepth,
        four_flows_strictness: fourFlowsStrictness,
        items,
      },
    );
  };

  const severityLabel = (s: string) => {
    switch (s) {
      case 'error':
        return '错误';
      case 'warning':
        return '警告';
      case 'info':
        return '提示';
      default:
        return s;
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

  const base = import.meta.env.BASE_URL;

  const batchDoneCount =
    batchRows?.filter((r) => r.status === 'done').length ?? 0;

  return (
    <div className="app-container">
      <header>
        <h1>资质审核工具</h1>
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
                disabled={loading || batchRunning}
              />
              <p className="help-text">
                上传本地资质材料压缩包；目录与命名越规范，识别越稳定。
              </p>
            </div>

            <div className="form-group batch-upload-group">
              <label htmlFor="batch_archives">1b. 批量材料包（可选）</label>
              <input
                type="file"
                id="batch_archives"
                accept=".zip"
                multiple
                onChange={(e) => handleBatchFilesChange(e.target.files)}
                disabled={loading || batchRunning}
              />
              <p className="help-text">
                可多选多个 .zip，<strong>串行</strong>依次审核（总耗时约为各包之和）。
                完成后在下方表格查看摘要，并可导出每条或合并 JSON 报告。请勿关闭页面直至全部跑完。
              </p>
              <div className="batch-toolbar">
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={handleBatchStart}
                  disabled={loading || batchRunning || batchFiles.length < 1}
                >
                  {batchRunning
                    ? `批量进行中… (${batchRows?.filter((r) => r.status === 'done' || r.status === 'error').length ?? 0}/${batchFiles.length})`
                    : '开始批量串行审核'}
                </button>
                {batchRows && batchDoneCount > 0 && !batchRunning && (
                  <button
                    type="button"
                    className="btn-secondary"
                    onClick={exportBatchMergedJson}
                  >
                    导出合并报告（JSON）
                  </button>
                )}
              </div>
              {batchFiles.length > 0 && (
                <p className="help-text batch-file-count">
                  已选 {batchFiles.length} 个文件（将按顺序逐个提交）
                </p>
              )}
            </div>

            <div className="form-group">
              <span className="field-label">2. 审核深度</span>
              <p className="help-text flow-scope">
                「仅门禁」会提前返回、不跑全量规则；若选此项，第 3 步对交易链四流无影响。{' '}
                <a
                  className="plan-ref-link"
                  href={`${base}audit-help-audit-depth.html`}
                  target="_blank"
                  rel="noopener noreferrer"
                  title="p0_gate 与 p1_full 的区别（新窗口）"
                >
                  说明
                </a>
              </p>
              <select
                id="audit_depth"
                className="flow-select"
                value={auditDepth}
                onChange={(e) =>
                  setAuditDepth(e.target.value as AuditDepth)
                }
                aria-label="审核深度"
                disabled={loading || batchRunning}
              >
                {AUDIT_DEPTH_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <span className="field-label">3. 业务链「四流」核验强度</span>
              <p className="help-text flow-scope">
                仅影响「合同 / 发票 / 资金 / 物流」是否齐备；规则{' '}
                <a
                  className="plan-ref-link"
                  href={`${base}audit-help-plan-3321.html`}
                  target="_blank"
                  rel="noopener noreferrer"
                  title="两套业务链、四流含义（新窗口）"
                >
                  PLAN-3.2.1-3.1
                </a>
                。若第 2 步为「仅门禁」，本项对四流无实际影响。
              </p>
              <select
                id="four_flows_strictness"
                className="flow-select"
                value={fourFlowsStrictness}
                onChange={(e) =>
                  setFourFlowsStrictness(e.target.value as FourFlowsStrictness)
                }
                aria-label="四流核验强度"
                disabled={loading || batchRunning}
              >
                {FOUR_FLOWS_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="audit_as_of_date">4. 审核基准日（可选）</label>
              <p className="help-text">
                用于「有效期」类比较的基准日；不填则由服务端按本次审核时间推导。与第 2、3
                步合并为 <code>optional_context</code>（基准日以本框为准，覆盖高级 JSON
                中的同名字段）。{' '}
                <a
                  className="plan-ref-link"
                  href={`${base}audit-help-optional-context.html`}
                  target="_blank"
                  rel="noopener noreferrer"
                  title="合并规则与字段说明（新窗口）"
                >
                  可选上下文说明
                </a>
              </p>
              <input
                type="date"
                id="audit_as_of_date"
                value={auditAsOfDate}
                onChange={(e) => setAuditAsOfDate(e.target.value)}
                aria-label="审核基准日"
                disabled={loading || batchRunning}
              />

              <details className="advanced-context">
                <summary>高级：其它 JSON（集成 / 调试）</summary>
                <p className="help-text">
                  与上方合并；勿写 <code>audit_depth</code>、
                  <code>four_flows_strictness</code>（以第 2、3 步为准）。勿写未在 schema
                  声明的键。
                </p>
                <textarea
                  id="extra_context"
                  rows={4}
                  value={extraContextStr}
                  onChange={(e) => setExtraContextStr(e.target.value)}
                  spellCheck={false}
                  placeholder="{}"
                  aria-label="其它可选上下文 JSON"
                  disabled={loading || batchRunning}
                />
              </details>
            </div>

            <button
              type="submit"
              disabled={loading || batchRunning}
              className="submit-btn"
            >
              {loading
                ? '审核进行中，大材料包可能需数分钟，请勿关闭页面…'
                : '提交审核（单个包）'}
            </button>
          </form>
        </section>

        {batchRows && batchRows.length > 0 && (
          <section className="form-section batch-results-section">
            <h2 className="batch-results-title">批量审核结果</h2>
            <div className="batch-table-wrap">
              <table className="batch-table">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>文件</th>
                    <th>状态</th>
                    <th>耗时</th>
                    <th>摘要</th>
                    <th>导出</th>
                  </tr>
                </thead>
                <tbody>
                  {batchRows.map((r, idx) => (
                    <tr key={r.id} className={`batch-status-${r.status}`}>
                      <td>{idx + 1}</td>
                      <td className="batch-filename" title={r.fileName}>
                        {r.fileName}
                      </td>
                      <td>
                        {r.status === 'pending' && '待处理'}
                        {r.status === 'running' && '进行中'}
                        {r.status === 'done' && '完成'}
                        {r.status === 'error' && '失败'}
                      </td>
                      <td>
                        {r.durationMs != null
                          ? `${(r.durationMs / 1000).toFixed(1)} s`
                          : '—'}
                      </td>
                      <td className="batch-summary">{summarizeRow(r)}</td>
                      <td>
                        {r.status === 'done' && r.payload ? (
                          <button
                            type="button"
                            className="btn-link"
                            onClick={() => exportBatchRowJson(r)}
                          >
                            JSON
                          </button>
                        ) : (
                          '—'
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        <section className="result-section">
          {sysError && (
            <div className="alert alert-error">
              <strong>系统错误：</strong> {sysError}
            </div>
          )}

          {lastRequestDurationMs != null &&
            (auditResult || skillError) &&
            !sysError && (
              <p className="request-timing result-timing-standalone">
                本轮请求耗时（含上传、ETL、推理）：约{' '}
                <strong>{(lastRequestDurationMs / 1000).toFixed(1)}</strong> 秒
                {submittedAuditDepth === 'p0_gate' && (
                  <span className="timing-note">
                    {' '}
                    · 已选「仅门禁」：服务端不跑阶段 2 全量规则；ETL 仍为全量。
                  </span>
                )}
              </p>
            )}

          {skillError && (
            <div className="alert alert-error">
              <h3>流程错误</h3>
              <p>
                <strong>代码：</strong> {skillError.code}
              </p>
              <p>
                <strong>说明：</strong> {skillError.message}
              </p>
              <p className="batch-toolbar" style={{ marginTop: '0.75rem' }}>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() =>
                    triggerDownloadJson(
                      `audit-error-${safeDownloadBasename(file?.name || skillError.code)}.json`,
                      {
                        export_kind: 'specaudit-single-skill-error',
                        file_name: file?.name ?? null,
                        duration_ms: lastRequestDurationMs,
                        response: { skill_error: skillError },
                      },
                    )
                  }
                >
                  导出本次响应 JSON
                </button>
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
              {submittedAuditDepth === 'p0_gate' && (
                <div className="alert alert-info coarse-mode-banner">
                  <strong>粗筛（p0_gate）：</strong>
                  优先展示包级硬缺失与执照门禁结论；不执行 §3.2.1
                  阶段 2 细项（四流、财报成对、税务窗口等）。对比效率时请与「完整审核」各跑
                  同一 zip，看耗时与 <code>rule_violations</code> 条数差异。
                </div>
              )}
              <div
                className={`verdict-banner ${getVerdictStyle(auditResult.verdict)}`}
              >
                <h2>审核结论: {auditResult.verdict.toUpperCase()}</h2>
                <span className="audit-id">编号: {auditResult.audit_id}</span>
              </div>

              {auditResult.summary_for_operator && (
                <div className="summary-box">
                  <strong>运营摘要：</strong>
                  <p>{auditResult.summary_for_operator}</p>
                </div>
              )}

              <div className="details-box single-export-box">
                <button
                  type="button"
                  className="btn-secondary"
                    onClick={() =>
                    triggerDownloadJson(
                      `audit-${safeDownloadBasename(file?.name || auditResult.audit_id)}.json`,
                      {
                        export_kind: 'specaudit-single-audit-response',
                        file_name: file?.name ?? null,
                        duration_ms: lastRequestDurationMs,
                        response: { audit_result: auditResult },
                      },
                    )
                  }
                >
                  导出本次审核 JSON
                </button>
                <p className="help-text">
                  含完整 <code>audit_result</code>，便于归档或与 CLI 对照。
                </p>
              </div>

              {auditResult.hard_missing && auditResult.hard_missing.length > 0 && (
                <div className="details-box">
                  <h3>缺失材料 / 解析失败</h3>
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
                    <h3>规则违背项</h3>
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
                                {severityLabel(rule.severity)}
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
