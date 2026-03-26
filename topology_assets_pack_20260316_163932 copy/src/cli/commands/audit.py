"""
Audit Command - Run Topology and Quality Audits
"""

import json
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

# Add grandparent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.utils.galois_checker import GaloisChecker

console = Console()

audit_app = typer.Typer(help="Run system audits")


@audit_app.command("topology")
def audit_topology(
    plan_file: Path = typer.Argument(
        "plan_tree.json",
        help="Path to plan tree JSON file"
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Save audit report to file"
    ),
    format: str = typer.Option(
        "table",
        "--format",
        "-f",
        help="Output format: table, json, text"
    )
):
    """
    Run Galois topology audit on plan tree.

    Checks for:
    - Circular dependencies
    - Orphaned tasks
    - Unreachable nodes
    """
    console.print(f"\n[bold cyan]Topology Audit[/bold cyan]: {plan_file}\n")

    if not plan_file.exists():
        console.print(f"[red]Error:[/red] File not found: {plan_file}")
        raise typer.Exit(code=1)

    try:
        # Run Galois checker
        checker = GaloisChecker(str(plan_file))
        result = checker.audit()

        # Display results based on format
        if format == "json":
            _display_json(result, output)
        elif format == "text":
            _display_text(result, output)
        else:  # table (default)
            _display_table(result, output)

        # Exit code based on severity
        severity = result.get("severity", 0)
        if severity >= 0.8:
            console.print("\n[red]Critical issues detected[/red]")
            raise typer.Exit(code=2)
        elif severity >= 0.3:
            console.print("\n[yellow]Warnings detected[/yellow]")
            raise typer.Exit(code=1)
        else:
            console.print("\n[green]✓ Audit passed[/green]")

    except Exception as e:
        console.print(f"\n[red]Audit failed:[/red] {e}")
        if "--debug" in sys.argv:
            import traceback
            traceback.print_exc()
        raise typer.Exit(code=1)


def _display_table(result: dict, output: Optional[Path]):
    """Display audit results as rich table."""
    # Main metrics table
    table = Table(title="Topology Audit Report", show_header=True)
    table.add_column("Metric", style="cyan", width=20)
    table.add_column("Value", style="yellow")

    table.add_row("Iteration", str(result.get("iteration", "N/A")))
    table.add_row(
        "Valid DAG",
        "[green][OK] YES[/green]" if result.get("is_valid_dag") else "[red][!!] NO[/red]"
    )

    stats = result.get("graph_stats", {})
    table.add_row("Total Nodes", str(stats.get("total_nodes", 0)))
    table.add_row("Total Edges", str(stats.get("total_edges", 0)))
    table.add_row("Max Depth", str(stats.get("max_depth", 0)))
    table.add_row("Is DAG", str(stats.get("is_dag", False)))

    severity = result.get("severity", 0)
    severity_color = "green" if severity < 0.3 else ("yellow" if severity < 0.8 else "red")
    table.add_row("Severity", f"[{severity_color}]{severity:.2f}[/{severity_color}]")

    console.print(table)

    # Violations table
    violations = result.get("violations", [])
    if violations:
        console.print("\n[yellow]Violations Detected:[/yellow]\n")

        for v in violations:
            v_type = v.get("type", "unknown")
            v_severity = v.get("severity", 0)
            v_message = v.get("message", "")
            v_nodes = v.get("nodes", [])

            panel = Panel(
                f"[yellow]Message:[/yellow] {v_message}\n"
                f"[yellow]Affected Nodes:[/yellow] {', '.join(v_nodes) if v_nodes else 'None'}\n"
                f"[yellow]Severity:[/yellow] {v_severity:.2f}",
                title=f"[red]{v_type}[/red]",
                border_style="red"
            )
            console.print(panel)

    # Recommendations
    recommendations = result.get("recommendations", [])
    if recommendations:
        console.print("\n[cyan]Recommendations:[/cyan]")
        for i, rec in enumerate(recommendations, 1):
            console.print(f"  {i}. {rec}")

    # Save if output specified
    if output:
        with open(output, 'w') as f:
            json.dump(result, f, indent=2)
        console.print(f"\n[green][OK][/green] Report saved to {output}")


def _display_json(result: dict, output: Optional[Path]):
    """Display audit results as JSON."""
    json_str = json.dumps(result, indent=2)
    console.print(json_str)

    if output:
        with open(output, 'w') as f:
            f.write(json_str)
        console.print(f"\n[green][OK][/green] Report saved to {output}")


def _display_text(result: dict, output: Optional[Path]):
    """Display audit results as plain text."""
    lines = []
    lines.append("=" * 60)
    lines.append("GALOIS TOPOLOGY AUDIT REPORT")
    lines.append("=" * 60)

    lines.append(f"Iteration: {result.get('iteration', 'N/A')}")
    lines.append(f"Overall Severity: {result.get('severity', 0):.2f}")
    lines.append(f"Valid DAG: {'YES' if result.get('is_valid_dag') else 'NO'}")

    stats = result.get("graph_stats", {})
    lines.append("\nGraph Statistics:")
    lines.append(f"  - Total Nodes: {stats.get('total_nodes', 0)}")
    lines.append(f"  - Total Edges: {stats.get('total_edges', 0)}")
    lines.append(f"  - Max Depth: {stats.get('max_depth', 0)}")
    lines.append(f"  - Is DAG: {stats.get('is_dag', False)}")

    violations = result.get("violations", [])
    if violations:
        lines.append("\nViolations Detected:")
        for i, v in enumerate(violations, 1):
            lines.append(f"\n  [{i}] {v.get('type', 'unknown')} (severity: {v.get('severity', 0):.1f})")
            lines.append(f"      {v.get('message', '')}")
            nodes = v.get('nodes', [])
            if nodes:
                lines.append(f"      Affected nodes: {', '.join(nodes)}")

    recommendations = result.get("recommendations", [])
    if recommendations:
        lines.append("\nRecommendations:")
        for i, rec in enumerate(recommendations, 1):
            lines.append(f"  {i}. {rec}")

    lines.append("\n" + "=" * 60)

    text_output = "\n".join(lines)
    console.print(text_output)

    if output:
        with open(output, 'w') as f:
            f.write(text_output)
        console.print(f"\n[green][OK][/green] Report saved to {output}")


@audit_app.command("history")
def audit_history(
    plan_file: Path = typer.Argument(
        "plan_tree.json",
        help="Path to plan tree JSON file"
    )
):
    """
    Display audit history from plan tree.
    """
    console.print(f"\n[bold cyan]Audit History[/bold cyan]: {plan_file}\n")

    if not plan_file.exists():
        console.print(f"[red]Error:[/red] File not found: {plan_file}")
        raise typer.Exit(code=1)

    try:
        with open(plan_file, 'r') as f:
            plan = json.load(f)

        history = plan.get("audit_history", [])

        if not history:
            console.print("[yellow]No audit history found[/yellow]")
            return

        table = Table(title="Audit History")
        table.add_column("Audit ID", style="cyan")
        table.add_column("Timestamp", style="yellow")
        table.add_column("Auditor", style="green")
        table.add_column("Result", style="magenta")
        table.add_column("Severity", style="red")

        for record in history:
            table.add_row(
                record.get("audit_id", "N/A"),
                record.get("timestamp", "N/A"),
                record.get("auditor", "N/A"),
                record.get("result", "N/A"),
                f"{record.get('severity', 0):.2f}"
            )

        console.print(table)

    except Exception as e:
        console.print(f"\n[red]Error:[/red] {e}")
        raise typer.Exit(code=1)


def register_audit_command(main_app: typer.Typer):
    """Register audit command to main app."""
    main_app.add_typer(audit_app, name="audit")
