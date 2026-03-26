"""CLI for standalone Topology Gate audits."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.topology_gate.engine import (
    DEFAULT_POLICY,
    build_result,
    classify_violations,
    derive_decision,
    load_baseline,
    load_suppressions,
    load_yaml,
    result_to_sarif,
    save_baseline,
    update_metrics_snapshot,
    validate_result_schema,
)
from src.utils.galois_checker import GaloisChecker

console = Console()
app = typer.Typer(help="Topology Gate - standalone topology auditor")


def _write_output(output: Optional[Path], content: str) -> None:
    if not output:
        return
    output.write_text(content, encoding="utf-8")
    console.print(f"\n[green][OK][/green] Report saved to {output}")


def _display_table(result: dict) -> None:
    table = Table(title="Topology Gate Report", show_header=True)
    table.add_column("Metric", style="cyan", width=22)
    table.add_column("Value", style="yellow")

    table.add_row("Run ID", str(result.get("run_id", "N/A")))
    table.add_row("Timestamp", str(result.get("timestamp", "N/A")))
    table.add_row("Gate Decision", str(result.get("gate_decision", "unknown")).upper())
    table.add_row("Policy Version", str(result.get("policy_version", "unknown")))
    table.add_row("Decision Reason", str(result.get("decision_reason", "")))
    table.add_row(
        "Valid DAG",
        "[green][OK] YES[/green]" if result.get("stats", {}).get("is_dag") else "[red][!!] NO[/red]",
    )

    stats = result.get("stats", {})
    table.add_row("Total Nodes", str(stats.get("total_nodes", 0)))
    table.add_row("Total Edges", str(stats.get("total_edges", 0)))
    table.add_row("Max Depth", str(stats.get("max_depth", 0)))
    table.add_row("Is DAG", str(stats.get("is_dag", False)))

    severity = result.get("severity", 0.0)
    sev_color = "green" if severity < 0.3 else ("yellow" if severity < 0.8 else "red")
    table.add_row("Severity", f"[{sev_color}]{severity:.2f}[/{sev_color}]")
    console.print(table)

    violations = result.get("violations", [])
    if violations:
        console.print("\n[yellow]Violations Detected:[/yellow]\n")
        for violation in violations:
            status = violation.get("status", "new")
            reason = violation.get("suppression_reason") or "N/A"
            panel = Panel(
                f"[yellow]Message:[/yellow] {violation.get('message', '')}\n"
                f"[yellow]Affected Nodes:[/yellow] {', '.join(violation.get('nodes', [])) or 'None'}\n"
                f"[yellow]Severity:[/yellow] {violation.get('severity', 0):.2f}\n"
                f"[yellow]Status:[/yellow] {status}\n"
                f"[yellow]Suppression Reason:[/yellow] {reason}\n"
                f"[yellow]Fingerprint:[/yellow] {violation.get('fingerprint', '')}",
                title=f"[red]{violation.get('type', 'unknown')}[/red]",
                border_style="red",
            )
            console.print(panel)


def _display_text(result: dict) -> str:
    lines = [
        "=" * 60,
        "TOPOLOGY GATE AUDIT REPORT",
        "=" * 60,
        f"Run ID: {result.get('run_id', 'N/A')}",
        f"Timestamp: {result.get('timestamp', 'N/A')}",
        f"Gate Decision: {str(result.get('gate_decision', 'unknown')).upper()}",
        f"Policy Version: {result.get('policy_version', 'unknown')}",
        f"Decision Reason: {result.get('decision_reason', '')}",
        f"Overall Severity: {result.get('severity', 0):.2f}",
        f"Valid DAG: {'YES' if result.get('stats', {}).get('is_dag') else 'NO'}",
    ]
    stats = result.get("stats", {})
    lines.extend(
        [
            "",
            "Graph Statistics:",
            f"  - Total Nodes: {stats.get('total_nodes', 0)}",
            f"  - Total Edges: {stats.get('total_edges', 0)}",
            f"  - Max Depth: {stats.get('max_depth', 0)}",
            f"  - Is DAG: {stats.get('is_dag', False)}",
        ]
    )
    violations = result.get("violations", [])
    if violations:
        lines.append("\nViolations Detected:")
        for index, violation in enumerate(violations, 1):
            lines.append(
                f"  [{index}] {violation.get('type', 'unknown')} "
                f"(severity: {violation.get('severity', 0):.1f})"
            )
            lines.append(f"      {violation.get('message', '')}")
            lines.append(f"      status={violation.get('status', 'new')}")
            lines.append(f"      fingerprint={violation.get('fingerprint', '')}")
    governance = result.get("governance", {})
    lines.extend(
        [
            "",
            "Governance Summary:",
            f"  - New Violations: {governance.get('new_count', 0)}",
            f"  - Known Violations: {governance.get('known_count', 0)}",
            f"  - Suppressed Violations: {governance.get('suppressed_count', 0)}",
        ]
    )
    lines.append("\n" + "=" * 60)
    return "\n".join(lines)


@app.command("audit")
def audit_topology(
    plan_file: Path = typer.Argument("plan_tree.json", help="Path to plan tree JSON file"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Save report to file"),
    output_format: str = typer.Option("table", "--format", "-f", help="table/json/text"),
    policy_path: Path = typer.Option(
        Path("config/topology-gate-policy.yaml"), "--policy", help="Policy file path"
    ),
    baseline_path: Path = typer.Option(
        Path("baseline/topology-baseline.json"), "--baseline", help="Baseline file path"
    ),
    suppressions_path: Path = typer.Option(
        Path("suppressions/topology-suppressions.yaml"),
        "--suppressions",
        help="Suppressions file path",
    ),
    schema_path: Path = typer.Option(
        Path("schemas/topology-gate-result.schema.json"), "--schema", help="Result schema path"
    ),
    update_baseline: bool = typer.Option(
        False, "--update-baseline", help="Update baseline with current active fingerprints"
    ),
    baseline_updated_by: str = typer.Option(
        "cli", "--baseline-updated-by", help="Actor tag for baseline update records"
    ),
    sarif_output: Optional[Path] = typer.Option(
        Path("reports/topology-gate.sarif"), "--sarif-output", help="SARIF output path"
    ),
    metrics_output: Optional[Path] = typer.Option(
        Path("reports/metrics/topology-gate-metrics.json"),
        "--metrics-output",
        help="Metrics snapshot output path",
    ),
    warn_as_pass: bool = typer.Option(
        False, "--warn-as-pass", help="Return pass exit code for warn decision (observation window)"
    ),
    skip_schema_validation: bool = typer.Option(
        False, "--skip-schema-validation", help="Skip JSON schema validation"
    ),
) -> None:
    """Run topology gate on a plan tree."""
    console.print(f"\n[bold cyan]Topology Gate Audit[/bold cyan]: {plan_file}\n")
    if not plan_file.exists():
        console.print(f"[red]Error:[/red] File not found: {plan_file}")
        raise typer.Exit(code=1)

    try:
        raw_result = GaloisChecker(str(plan_file)).audit()
        policy = load_yaml(policy_path, DEFAULT_POLICY)
        baseline = load_baseline(baseline_path)
        suppressions, suppression_warnings = load_suppressions(
            suppressions_path, policy.get("governance", {})
        )
        classified, governance = classify_violations(
            raw_result.get("violations", []), baseline, suppressions
        )
        decision, severity, decision_reason = derive_decision(
            classified, policy.get("decision_thresholds", {})
        )

        if suppression_warnings:
            console.print("\n[yellow]Suppression warnings:[/yellow]")
            for warning in suppression_warnings:
                console.print(f"  - {warning}")

        if update_baseline:
            active_fingerprints = [v["fingerprint"] for v in classified if v["status"] != "suppressed"]
            save_baseline(
                baseline_path,
                active_fingerprints,
                updated_by=baseline_updated_by,
                reason="explicit-update",
            )
            console.print(f"[green][OK][/green] Baseline updated: {baseline_path}")

        sarif_payload = result_to_sarif(
            {
                "version": "1.0.0",
                "violations": classified,
            },
            plan_file=plan_file,
        )
        sarif_path_str = None
        if sarif_output:
            sarif_output.parent.mkdir(parents=True, exist_ok=True)
            sarif_output.write_text(json.dumps(sarif_payload, indent=2), encoding="utf-8")
            sarif_path_str = str(sarif_output)

        result = build_result(
            raw_result=raw_result,
            policy=policy,
            classified_violations=classified,
            governance_counts=governance,
            decision=decision,
            severity=severity,
            decision_reason=decision_reason,
            policy_version=str(policy.get("version", "1.0.0")),
            governance_warnings=suppression_warnings,
            json_artifact=str(output) if output else None,
            sarif_artifact=sarif_path_str,
        )

        if metrics_output:
            metrics_summary = update_metrics_snapshot(metrics_output, result)
            console.print(
                f"[cyan]Metrics updated:[/cyan] runs={metrics_summary.get('summary', {}).get('runs', 0)} "
                f"block_rate={metrics_summary.get('summary', {}).get('block_rate', 0)}"
            )

        if not skip_schema_validation:
            validate_result_schema(result, schema_path)

        if output_format == "json":
            rendered = json.dumps(result, indent=2, ensure_ascii=False)
            console.print(rendered)
            _write_output(output, rendered)
        elif output_format == "text":
            rendered = _display_text(result)
            console.print(rendered)
            _write_output(output, rendered)
        else:
            _display_table(result)
            if output:
                _write_output(output, json.dumps(result, indent=2, ensure_ascii=False))

        exit_codes = policy.get("exit_codes", {"pass": 0, "warn": 1, "block": 2})
        if decision == "block":
            console.print("\n[red]Critical issues detected. Pipeline must stop immediately.[/red]")
            raise typer.Exit(code=int(exit_codes.get("block", 2)))
        if decision == "warn":
            console.print("\n[yellow]Warnings detected.[/yellow]")
            if warn_as_pass:
                console.print(
                    "[yellow]Warn observation window active: returning pass exit code for this run.[/yellow]"
                )
                raise typer.Exit(code=int(exit_codes.get("pass", 0)))
            raise typer.Exit(code=int(exit_codes.get("warn", 1)))
        console.print("\n[green][OK] Audit passed[/green]")
    except typer.Exit:
        raise
    except Exception as exc:
        console.print(f"\n[red]Audit failed:[/red] {exc}")
        raise typer.Exit(code=1)


def main() -> None:
    app()

