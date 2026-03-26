"""Result contract, governance and SARIF bridge for Topology Gate."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple
from uuid import uuid4

import yaml
from jsonschema import validate as jsonschema_validate

DEFAULT_POLICY: Dict[str, Any] = {
    "version": "1.0.0",
    "decision_thresholds": {"pass_lt": 0.3, "warn_lt": 0.8},
    "exit_codes": {"pass": 0, "warn": 1, "block": 2},
    "severity_overrides": {"default": "by-threshold", "on_new_high_severity_block": True},
    "governance": {
        "suppression_requires_owner": True,
        "suppression_requires_expiry": True,
        "suppression_requires_reason": True,
        "suppression_requires_ticket": True,
    },
}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_yaml(path: Path, default: Dict[str, Any]) -> Dict[str, Any]:
    if not path.exists():
        return default
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return default
    merged = json.loads(json.dumps(default))
    _deep_merge(merged, data)
    return merged


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> None:
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value


def load_baseline(path: Path) -> set[str]:
    if not path.exists():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return set()
    fingerprints = data.get("fingerprints", [])
    if not isinstance(fingerprints, list):
        return set()
    return {str(x) for x in fingerprints}


def save_baseline(
    path: Path,
    fingerprints: List[str],
    updated_by: str = "cli",
    reason: str = "explicit-update",
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    history: List[Dict[str, Any]] = []
    if path.exists():
        try:
            current = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(current, dict) and isinstance(current.get("history"), list):
                history = current["history"]
        except json.JSONDecodeError:
            history = []
    history.append(
        {
            "timestamp": _utc_now_iso(),
            "updated_by": updated_by,
            "reason": reason,
            "fingerprint_count": len(sorted(set(fingerprints))),
        }
    )
    payload = {
        "version": "1.0.0",
        "generated_at": _utc_now_iso(),
        "fingerprints": sorted(set(fingerprints)),
        "history": history[-100:],
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_suppressions(
    path: Path, governance_policy: Dict[str, Any] | None = None
) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    if not path.exists():
        return {}, []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    entries = data.get("suppressions", [])
    by_fingerprint: Dict[str, Dict[str, Any]] = {}
    warnings: List[str] = []
    if not isinstance(entries, list):
        return by_fingerprint, ["Suppressions file is invalid: suppressions must be a list"]

    governance_policy = governance_policy or {}
    require_owner = bool(governance_policy.get("suppression_requires_owner", True))
    require_expiry = bool(governance_policy.get("suppression_requires_expiry", True))
    require_reason = bool(governance_policy.get("suppression_requires_reason", True))
    require_ticket = bool(governance_policy.get("suppression_requires_ticket", True))

    now = datetime.now(timezone.utc)
    for index, item in enumerate(entries):
        if not isinstance(item, dict):
            warnings.append(f"Suppressions[{index}] ignored: entry is not an object")
            continue
        fingerprint = str(item.get("fingerprint", "")).strip()
        if not fingerprint:
            warnings.append(f"Suppressions[{index}] ignored: missing fingerprint")
            continue
        owner = str(item.get("owner", "")).strip()
        reason = str(item.get("reason", "")).strip()
        ticket = str(item.get("ticket", "")).strip()
        expires_at = str(item.get("expires_at", "")).strip()
        if require_owner and not owner:
            warnings.append(f"Suppressions[{index}] {fingerprint} ignored: missing owner")
            continue
        if require_reason and not reason:
            warnings.append(f"Suppressions[{index}] {fingerprint} ignored: missing reason")
            continue
        if require_ticket and not ticket:
            warnings.append(f"Suppressions[{index}] {fingerprint} ignored: missing ticket")
            continue
        if require_expiry and not expires_at:
            warnings.append(f"Suppressions[{index}] {fingerprint} ignored: missing expires_at")
            continue
        if expires_at:
            try:
                if datetime.fromisoformat(expires_at.replace("Z", "+00:00")) < now:
                    warnings.append(f"Suppressions[{index}] {fingerprint} ignored: expired")
                    continue
            except ValueError:
                warnings.append(f"Suppressions[{index}] {fingerprint} ignored: invalid expires_at")
                continue
        by_fingerprint[fingerprint] = {
            "reason": reason,
            "owner": owner,
            "ticket": ticket,
            "expires_at": expires_at,
        }
    return by_fingerprint, warnings


def violation_fingerprint(violation: Dict[str, Any]) -> str:
    payload = {
        "type": violation.get("type", ""),
        "nodes": sorted(str(x) for x in violation.get("nodes", [])),
        "message": violation.get("message", ""),
    }
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()[:16]


def classify_violations(
    raw_violations: List[Dict[str, Any]],
    baseline: set[str],
    suppressions: Dict[str, Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    enriched: List[Dict[str, Any]] = []
    new_count = 0
    known_count = 0
    suppressed_count = 0

    for item in raw_violations:
        fingerprint = violation_fingerprint(item)
        status = "new"
        suppression_reason = None
        if fingerprint in suppressions:
            status = "suppressed"
            suppression_reason = suppressions[fingerprint].get("reason", "")
            suppressed_count += 1
        elif fingerprint in baseline:
            status = "known"
            known_count += 1
        else:
            new_count += 1

        enriched.append(
            {
                "fingerprint": fingerprint,
                "type": item.get("type", "unknown"),
                "severity": float(item.get("severity", 0.0)),
                "message": item.get("message", ""),
                "nodes": [str(x) for x in item.get("nodes", [])],
                "status": status,
                "suppression_reason": suppression_reason,
                "suppression_ticket": (
                    suppressions.get(fingerprint, {}).get("ticket") if status == "suppressed" else None
                ),
                "details": item.get("details"),
            }
        )

    return enriched, {
        "new_count": new_count,
        "known_count": known_count,
        "suppressed_count": suppressed_count,
    }


def derive_decision(
    violations: List[Dict[str, Any]],
    thresholds: Dict[str, float],
) -> Tuple[str, float, str]:
    pass_lt = float(thresholds.get("pass_lt", 0.3))
    warn_lt = float(thresholds.get("warn_lt", 0.8))

    active = [v for v in violations if v["status"] != "suppressed"]
    new_items = [v for v in active if v["status"] == "new"]
    known_items = [v for v in active if v["status"] == "known"]

    new_max = max((v["severity"] for v in new_items), default=0.0)
    known_max = max((v["severity"] for v in known_items), default=0.0)
    effective_severity = max(new_max, known_max)

    if new_max >= warn_lt:
        return "block", effective_severity, f"new_max({new_max:.3f}) >= warn_lt({warn_lt:.3f})"
    if new_max >= pass_lt:
        return "warn", effective_severity, f"new_max({new_max:.3f}) >= pass_lt({pass_lt:.3f})"
    if known_max >= pass_lt:
        return "warn", effective_severity, f"known_max({known_max:.3f}) >= pass_lt({pass_lt:.3f})"
    return "pass", effective_severity, "no actionable violations exceed thresholds"


def build_result(
    raw_result: Dict[str, Any],
    policy: Dict[str, Any],
    classified_violations: List[Dict[str, Any]],
    governance_counts: Dict[str, int],
    decision: str,
    severity: float,
    decision_reason: str,
    policy_version: str,
    governance_warnings: List[str] | None = None,
    json_artifact: str | None = None,
    sarif_artifact: str | None = None,
) -> Dict[str, Any]:
    stats = raw_result.get("graph_stats", {})
    return {
        "version": "1.0.0",
        "run_id": str(uuid4()),
        "timestamp": _utc_now_iso(),
        "gate_decision": decision,
        "policy_version": policy_version,
        "decision_reason": decision_reason,
        "severity": round(severity, 6),
        "policy": {
            "version": policy_version,
            "thresholds": policy.get("decision_thresholds", {}),
        },
        "stats": {
            "total_nodes": int(stats.get("total_nodes", 0)),
            "total_edges": int(stats.get("total_edges", 0)),
            "max_depth": int(stats.get("max_depth", 0)),
            "is_dag": bool(stats.get("is_dag", False)),
        },
        "violations": classified_violations,
        "governance": {
            **governance_counts,
            "warnings": governance_warnings or [],
        },
        "artifacts": {"json": json_artifact, "sarif": sarif_artifact},
    }


def update_metrics_snapshot(metrics_path: Path, result: Dict[str, Any]) -> Dict[str, Any]:
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    now = _utc_now_iso()
    existing: Dict[str, Any] = {"version": "1.0.0", "snapshots": []}
    if metrics_path.exists():
        try:
            existing = json.loads(metrics_path.read_text(encoding="utf-8"))
            if not isinstance(existing, dict):
                existing = {"version": "1.0.0", "snapshots": []}
        except json.JSONDecodeError:
            existing = {"version": "1.0.0", "snapshots": []}
    snapshots = existing.get("snapshots", [])
    if not isinstance(snapshots, list):
        snapshots = []

    governance = result.get("governance", {})
    snapshot = {
        "timestamp": now,
        "run_id": result.get("run_id", ""),
        "gate_decision": result.get("gate_decision", "unknown"),
        "new_count": int(governance.get("new_count", 0)),
        "known_count": int(governance.get("known_count", 0)),
        "suppressed_count": int(governance.get("suppressed_count", 0)),
    }
    snapshots.append(snapshot)

    total = len(snapshots)
    block_count = sum(1 for s in snapshots if s.get("gate_decision") == "block")
    denom = sum(
        int(s.get("known_count", 0)) + int(s.get("suppressed_count", 0)) for s in snapshots
    )
    false_positive_return_rate = (
        sum(int(s.get("suppressed_count", 0)) for s in snapshots) / denom if denom > 0 else 0.0
    )

    payload = {
        "version": "1.0.0",
        "updated_at": now,
        "summary": {
            "runs": total,
            "block_rate": round(block_count / total, 6) if total > 0 else 0.0,
            "false_positive_return_rate": round(false_positive_return_rate, 6),
        },
        "snapshots": snapshots,
    }
    metrics_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def validate_result_schema(result: Dict[str, Any], schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema_validate(instance=result, schema=schema)


def result_to_sarif(result: Dict[str, Any], plan_file: Path) -> Dict[str, Any]:
    runs_results = []
    for violation in result.get("violations", []):
        level = "note"
        severity = float(violation.get("severity", 0.0))
        if severity >= 0.8:
            level = "error"
        elif severity >= 0.3:
            level = "warning"
        runs_results.append(
            {
                "ruleId": f"topology/{violation.get('type', 'unknown')}",
                "level": level,
                "message": {"text": violation.get("message", "")},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": str(plan_file)},
                            "region": {"startLine": 1},
                        }
                    }
                ],
                "fingerprints": {"primaryLocationLineHash": violation.get("fingerprint", "")},
            }
        )

    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "topology-gate",
                        "informationUri": "https://topology-gate.dev",
                        "version": result.get("version", "1.0.0"),
                    }
                },
                "results": runs_results,
            }
        ],
    }
