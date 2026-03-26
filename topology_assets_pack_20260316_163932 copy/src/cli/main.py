"""
Main CLI Entry Point for Project Prometheus
Implements command-line interface using Typer framework.
"""

import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.cli import __version__
from src.cli.commands.run import register_run_command
from src.cli.commands.audit import register_audit_command
from src.cli.commands.optimize import register_optimize_command
from src.cli.commands.wizard import register_wizard_command

# Initialize Typer app
app = typer.Typer(
    name="prometheus",
    help="Project Prometheus - Protocol-Driven Recursive Optimization System",
    add_completion=True,
    rich_markup_mode="rich"
)

# Initialize Rich console
console = Console()

# Register sub-commands
register_run_command(app)
register_audit_command(app)
register_optimize_command(app)
register_wizard_command(app)


@app.command()
def version():
    """Display Prometheus version information."""
    console.print(Panel.fit(
        f"[bold cyan]Project Prometheus[/bold cyan]\n"
        f"Version: [yellow]{__version__}[/yellow]\n"
        f"Engine: [green]Claude Sonnet 4.5[/green]",
        title="Version Info",
        border_style="cyan"
    ))


@app.command()
def status():
    """
    Display current system status and statistics.
    """
    from src.utils.galois_checker import GaloisChecker

    console.print("\n[bold cyan]Prometheus System Status[/bold cyan]\n")

    # Check plan_tree.json
    plan_tree_path = Path("plan_tree.json")
    if not plan_tree_path.exists():
        console.print("[red]Error:[/red] plan_tree.json not found")
        raise typer.Exit(code=1)

    # Run Galois audit
    try:
        checker = GaloisChecker(str(plan_tree_path))
        result = checker.audit()

        # Display results
        table = Table(title="Topology Audit Report")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="yellow")

        table.add_row("Iteration", str(result.get("iteration", "N/A")))
        table.add_row("Valid DAG", "✓ YES" if result.get("is_valid_dag") else "✗ NO")
        table.add_row("Total Nodes", str(result.get("graph_stats", {}).get("total_nodes", 0)))
        table.add_row("Total Edges", str(result.get("graph_stats", {}).get("total_edges", 0)))
        table.add_row("Max Depth", str(result.get("graph_stats", {}).get("max_depth", 0)))
        table.add_row("Severity", f"{result.get('severity', 0):.2f}")

        console.print(table)

        # Show violations if any
        violations = result.get("violations", [])
        if violations:
            console.print("\n[yellow]Violations Detected:[/yellow]")
            for v in violations:
                console.print(f"  • {v.get('type', 'unknown')}: {v.get('message', '')}")

    except Exception as e:
        console.print(f"[red]Error running audit:[/red] {e}")
        raise typer.Exit(code=1)


@app.callback()
def main_callback(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose output"),
    debug: bool = typer.Option(False, "--debug", "-d", help="Enable debug mode")
):
    """
    Project Prometheus CLI - Recursive Optimization System

    Use --help with any command to see detailed usage information.
    """
    # Store options in context
    ctx.obj = {
        "verbose": verbose,
        "debug": debug
    }

    if debug:
        console.print("[dim]Debug mode enabled[/dim]")


def cli_main():
    """CLI entry point."""
    try:
        app()
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation cancelled by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"\n[red]Fatal error:[/red] {e}")
        if "--debug" in sys.argv or "-d" in sys.argv:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    cli_main()
