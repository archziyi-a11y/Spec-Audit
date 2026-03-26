"""
Run Command - Execute Prometheus Optimization Loop

v4.0 (T008.2): Replaced all Mock code with real Agent calls.
v4.0 (T008.6): Added post-convergence synthesis engine.
- Generator: LLM-powered demand collapse via Minimax-M2.1
- Semantic Critic: Hybrid rule+LLM analysis via GPT-4o
- Oracle Critic: Web search + LLM + Hardware audit via DeepSeek Reasoner
- Optimizer: Gradient synthesis with HITL decision points
- Synthesis: Post-convergence ROADMAP + Execution Plan + Galois Report
"""

import asyncio
import json
import logging
import os
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Confirm
from rich.table import Table

# Add grandparent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.core.mcp_bus import get_mcp_bus
from src.core.hitl_handler import get_hitl_handler, HITLPrompt
from src.agents.generator import GeneratorAgent, GenerationSpec, CandidateNode, CollapseMode
from src.agents.critic_semantic import CriticSemanticAgent, SemanticReport
from src.agents.critic_oracle import CriticOracleAgent, OracleReport
from src.agents.optimizer import OptimizerAgent, GradientWeights

logger = logging.getLogger(__name__)

console = Console()

run_app = typer.Typer(help="Run Prometheus optimization loop")


@dataclass
class OuterLoopConvergenceController:
    """Cross-iteration convergence controller for outer optimization loop."""
    improve_eps: float = 0.005
    best_score: float = 0.0
    no_improve_rounds: int = 0
    history: list[float] = field(default_factory=list)

    def decide(
        self,
        composite: float,
        last_ops: list[str],
        strain_level: str = "none",
    ) -> str:
        """Return one of: continue | force_regenerate | stop_no_gain."""
        self.history.append(composite)
        if composite > self.best_score + self.improve_eps:
            self.best_score = composite
            self.no_improve_rounds = 0
        else:
            self.no_improve_rounds += 1

        passive_ratio = self._passive_ratio(last_ops)
        low_score = composite < 0.68
        naming_heavy = passive_ratio > 0.7

        # Require at least 2 observations before forcing intervention.
        if len(self.history) >= 2 and low_score and self.no_improve_rounds >= 2:
            return "force_regenerate"
        if (
            len(self.history) >= 2
            and composite < 0.72
            and naming_heavy
            and self.no_improve_rounds >= 2
        ):
            return "force_regenerate"
        if self.no_improve_rounds >= 4 and strain_level in {"none", "comfortable", "tight"}:
            return "stop_no_gain"
        return "continue"

    def on_regenerated(self) -> None:
        """Reset stagnation counters after outer-loop regeneration."""
        self.no_improve_rounds = 0

    @staticmethod
    def _passive_ratio(ops: list[str]) -> float:
        if not ops:
            return 1.0
        passive_keys = ("skip", "rename", "mark_risk")
        structural_keys = (
            "restructure",
            "add_detail",
            "regenerate",
            "patch:add_child",
            "patch:update_node",
            "patch:move_subtree",
            "patch:delete_node",
        )
        passive = 0
        structural = 0
        for op in ops:
            low = str(op).lower()
            if any(k in low for k in structural_keys):
                structural += 1
            elif any(k in low for k in passive_keys):
                passive += 1
        total = passive + structural
        if total <= 0:
            return 1.0
        return passive / total


def hitl_callback(prompt: HITLPrompt):
    """Display HITL prompt in CLI and collect user response."""
    console.print("\n" + "=" * 70)
    console.print("[bold yellow]HUMAN INTERVENTION REQUIRED[/bold yellow]")
    console.print("=" * 70)

    console.print(f"\n[cyan]Context:[/cyan] {prompt.context}")
    console.print(f"\n[bold]Question:[/bold] {prompt.question}")

    console.print("\n[cyan]Options:[/cyan]")
    for i, option in enumerate(prompt.options, 1):
        console.print(f"  {i}. {option}")

    console.print(f"\n[green]System Recommendation:[/green] {prompt.recommendation}")

    # Display current plan
    plan = prompt.current_plan
    console.print(f"\n[cyan]Current Plan:[/cyan] {plan.get('id', 'unknown')}")
    console.print(f"[cyan]Composite Score:[/cyan] {prompt.gradients.get('composite_score', 'N/A')}")

    # Get user decision
    console.print("\n" + "=" * 70)
    choice = typer.prompt(
        "Your decision (1-4 or type custom feedback)",
        default="1"
    )

    # Parse decision
    from src.core.hitl_handler import HITLDecision

    decision_map = {
        "1": HITLDecision.CONTINUE,
        "2": HITLDecision.ABORT,
        "3": HITLDecision.MODIFY,
        "4": HITLDecision.DEFER
    }

    if choice in decision_map:
        decision = decision_map[choice]
        feedback = ""
    else:
        # Custom feedback
        decision = HITLDecision.MODIFY
        feedback = choice

    # Submit response
    hitl = get_hitl_handler()
    hitl.submit_response(
        prompt_id=prompt.id,
        decision=decision,
        feedback=feedback
    )

    console.print(f"[green]Decision submitted:[/green] {decision.name}")


@run_app.command("full")
def run_full(
    demand_file: Optional[Path] = typer.Option(
        None,
        "--demand",
        "-d",
        help="Path to demand specification JSON file"
    ),
    max_iterations: int = typer.Option(
        10,
        "--max-iter",
        "-m",
        help="Maximum optimization iterations"
    ),
    enable_hitl: bool = typer.Option(
        True,
        "--hitl/--no-hitl",
        help="Enable human-in-the-loop decision points"
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file for final plan"
    ),
    synthesize: bool = typer.Option(
        True,
        "--synthesize/--no-synthesize",
        help="Generate synthesis deliverables (ROADMAP, Execution Plan, Galois Report)"
    )
):
    """
    Run complete Prometheus optimization loop.

    Executes: Demand → Generator → Critics → Optimizer (with HITL)
    """
    console.print("\n[bold cyan]Prometheus Optimization Loop[/bold cyan]\n")

    # Load demand
    demand = _load_demand(demand_file)

    # Display objective (handle flat str or nested dict)
    raw_obj = demand.get('objective', 'N/A')
    if isinstance(raw_obj, dict):
        console.print(f"\n[cyan]Objective:[/cyan] {raw_obj.get('primary', 'N/A')}")
    else:
        console.print(f"\n[cyan]Objective:[/cyan] {raw_obj}")
    constraints = demand.get('constraints', [])
    if isinstance(constraints, dict):
        tech = constraints.get('technical', [])
        desc_list = [t.get('description', str(t)) if isinstance(t, dict) else str(t) for t in tech]
        console.print(f"[cyan]Constraints:[/cyan] {'; '.join(desc_list)}")
    elif isinstance(constraints, list):
        console.print(f"[cyan]Constraints:[/cyan] {', '.join(str(c) for c in constraints)}")
    else:
        console.print(f"[cyan]Constraints:[/cyan] {constraints}")

    # Confirm execution
    if not Confirm.ask("\nProceed with optimization?", default=True):
        console.print("[yellow]Operation cancelled[/yellow]")
        raise typer.Exit()

    # Run async optimization
    try:
        result = asyncio.run(_run_optimization_async(
            demand=demand,
            max_iterations=max_iterations,
            enable_hitl=enable_hitl,
            enable_synthesis=synthesize
        ))

        console.print("\n[bold green]✓ Optimization Complete[/bold green]")
        console.print(f"\nFinal Score: [yellow]{result.get('final_score', 0):.3f}[/yellow]")
        console.print(f"Initial Score: [dim]{result.get('initial_score', 0):.3f}[/dim]")
        console.print(f"Iterations: [cyan]{result.get('iterations', 0)}[/cyan]")
        console.print(f"Decision: [green]{result.get('decision', 'UNKNOWN')}[/green]")
        console.print(f"Improvement: [yellow]{result.get('improvement', 0):.4f}[/yellow]")

        # Display score breakdown
        console.print(f"\n[cyan]Score Breakdown:[/cyan]")
        console.print(f"  Semantic:     {result.get('semantic_score', 0):.3f}")
        console.print(f"  Oracle:       {result.get('oracle_score', 0):.3f} ({result.get('oracle_method', 'unknown')})")
        console.print(f"  Topological:  {result.get('topological_score', 0):.3f}")
        if result.get('oracle_strain', 'none') != 'none':
            console.print(f"  HW Strain:    [red]{result.get('oracle_strain')}[/red]")

        # Save output
        output_path = output or Path("prometheus_output.json")
        # Remove candidate_tree from saved output if too large
        save_data = {k: v for k, v in result.items() if k != "candidate_tree"}
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, indent=2, ensure_ascii=False)
        console.print(f"\n[green]✓[/green] Results saved to {output_path}")

        # Save candidate tree separately if output specified
        if output:
            tree_path = output.with_suffix('.tree.json')
            if result.get("candidate_tree"):
                with open(tree_path, 'w', encoding='utf-8') as f:
                    json.dump(result["candidate_tree"], f, indent=2, ensure_ascii=False)
                console.print(f"[green]✓[/green] Plan tree saved to {tree_path}")

    except Exception as e:
        console.print(f"\n[red]Error during optimization:[/red] {e}")
        if "--debug" in sys.argv:
            import traceback
            traceback.print_exc()
        raise typer.Exit(code=1)


async def _run_optimization_async(
    demand: dict,
    max_iterations: int,
    enable_hitl: bool,
    enable_synthesis: bool = True
) -> Dict[str, Any]:
    """
    Execute the real Prometheus optimization loop.

    v4.0 (T008.2): ALL REAL — No mock code.

    Pipeline:
      Phase 1: Demand → Generator.generate(spec) → CandidateNode tree
      Phase 2: CandidateNode → SemanticCritic.analyze() + OracleCritic.analyze()
      Phase 3: Reports → Optimizer.optimize() (with HITL)
      Phase 4: Save plan_tree.json output
    """
    # Initialize MCP Bus (protocol-layer skeleton — registration only, no message loop)
    bus = get_mcp_bus()

    # Initialize HITL
    hitl = get_hitl_handler()
    if enable_hitl:
        hitl.set_callback(hitl_callback)
        hitl.enable()
    else:
        hitl.disable()

    # Initialize agents
    generator = GeneratorAgent(bus)
    semantic_critic = CriticSemanticAgent(bus)
    oracle_critic = CriticOracleAgent(bus)
    preflight = _run_llm_preflight_checks()
    if preflight:
        logger.info(
            "[run.py] LLM preflight: "
            f"ok={preflight.get('summary', {}).get('ok_count', 0)}/"
            f"{preflight.get('summary', {}).get('total', 0)}"
        )
    meta_eval = _evaluate_demand_meta_quality(demand)
    logger.info(
        "[run.py] Meta gate: "
        f"decision={meta_eval.get('decision')} "
        f"scores={meta_eval.get('scores', {})}"
    )
    if meta_eval.get("decision") == "block":
        return {
            "final_score": 0.0,
            "initial_score": 0.0,
            "iterations": 0,
            "decision": "REFINE",
            "improvement": 0.0,
            "plan_id": "",
            "semantic_score": 0.0,
            "oracle_score": 0.0,
            "oracle_method": "blocked_meta_gate",
            "oracle_strain": "none",
            "topological_score": 0.0,
            "candidate_tree": {},
            "regenerate_count": 0,
            "outer_no_improve_rounds": 0,
            "outer_best_score": 0.0,
            "sample_quality": "degraded",
            "sample_quality_reason": "meta_gate_block",
            "llm_preflight": preflight,
            "meta_demand_quality": meta_eval.get("scores", {}),
            "meta_gaps": meta_eval.get("gaps", {}),
            "meta_gate_decision": "block",
            "json_parse_stats": {},
            "acceptance_window": {},
            "timestamp": datetime.now().isoformat(),
        }

    # Read evaluation weights from demand (if provided), else use defaults
    custom_weights = _extract_evaluation_weights(demand)
    if custom_weights:
        weights = GradientWeights(
            semantic=custom_weights["semantic"],
            topological=custom_weights["topological"],
            oracle=custom_weights["oracle"]
        )
        logger.info(
            f"[run.py] Using demand-specified weights: "
            f"semantic={weights.semantic}, topological={weights.topological}, "
            f"oracle={weights.oracle}"
        )
    else:
        weights = GradientWeights(
            semantic=0.35,
            topological=0.40,
            oracle=0.25
        )
    optimizer = OptimizerAgent(bus, generator, weights)

    # Progress display
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:

        # ============================================================
        # Phase 1: Demand → Generator (REAL)
        # ============================================================
        task1 = progress.add_task("[cyan]Phase 1: Generating plan tree via LLM...", total=None)

        spec = _build_generation_spec(demand)
        spec.context["meta_planning_gate"] = {
            "scores": meta_eval.get("scores", {}),
            "gaps": meta_eval.get("gaps", {}),
            "decision": meta_eval.get("decision", "warn"),
        }
        if meta_eval.get("decision") == "warn":
            meta_feedback = (
                "Meta planning gate warning: prioritize unresolved demand gaps. "
                f"Missing assumptions={len(meta_eval.get('gaps', {}).get('missing_assumptions', []))}, "
                f"conflicts={len(meta_eval.get('gaps', {}).get('conflicts', []))}. "
                "Include explicit acceptance criteria for key branches."
            )
            spec.feedback = (
                f"{spec.feedback}\n{meta_feedback}".strip()
                if spec.feedback else meta_feedback
            )
        logger.info(f"[run.py] Generation spec: demand_text={spec.demand_text[:80]}...")

        candidate = await generator.generate(spec)
        sample_quality_label = "non-fallback"
        sample_quality_reason = ""
        sample_quality_history: List[str] = []
        iteration_composites: List[float] = []
        low_value_action_count = 0
        passive_action_count = 0
        total_action_count = 0

        progress.update(task1, completed=True)
        node_count = _count_nodes(candidate)
        if node_count < 30:
            sample_quality_label = "degraded"
            sample_quality_reason = f"small_tree:{node_count}"
        sample_quality_history.append(sample_quality_label)
        console.print(
            f"[green]✓[/green] Plan tree generated: "
            f"[cyan]{node_count}[/cyan] nodes, "
            f"root=[yellow]{candidate.name}[/yellow]"
        )

        # ============================================================
        # Iterative Evaluation-Optimization Loop (v4.3)
        # Phase 2 (Critics) + Phase 3 (Optimizer) run each iteration.
        # RegenerateRequested → re-run Phase 1 with Critic feedback.
        # ============================================================
        from src.core.exceptions import RegenerateRequested

        plan_tree_data = _load_plan_tree()
        regenerate_count = 0
        MAX_REGENERATES = 1  # Prevent infinite regeneration loops
        outer_controller = OuterLoopConvergenceController()
        last_outer_ops: list[str] = []
        last_composite = 0.0
        convergence_threshold = 0.85
        result = None
        semantic_report = None
        oracle_report = None
        topo_score = 0.0
        initial_composite = None

        for iteration in range(max_iterations):
            iter_label = f"[{iteration + 1}/{max_iterations}]"
            logger.info(f"[run.py] === Iteration {iter_label} ===")

            # ── Phase 2: Critics (re-evaluate every iteration) ──
            logger.info("[run.py] Phase 2: Running Semantic + Oracle critics")
            task2 = progress.add_task(
                f"[cyan]Phase 2 {iter_label}: Running Semantic + Oracle critics...",
                total=None,
            )

            topo_score = _run_galois_check(candidate)
            candidate.topological_score = topo_score

            semantic_report, oracle_report = await asyncio.gather(
                semantic_critic.analyze(candidate, demand=demand),
                oracle_critic.analyze(candidate, plan_tree=plan_tree_data),
            )

            # Assign scores to candidate for optimizer use
            candidate.semantic_score = semantic_report.overall_score
            candidate.oracle_score = oracle_report.overall_score

            # Log results (format preserved for frontend bridge.py regex matching)
            logger.info(
                f"[run.py] Semantic report: overall={semantic_report.overall_score:.3f}, "
                f"structural={semantic_report.structural_score:.3f}, "
                f"naming={semantic_report.naming_score:.3f}, "
                f"method={semantic_report.audit_method}"
            )
            logger.info(
                f"[run.py] Oracle report: overall={oracle_report.overall_score:.3f}, "
                f"method={oracle_report.audit_method}, "
                f"strain={oracle_report.strain_level}"
            )
            logger.info(
                f"[run.py] Topological score: {topo_score:.3f}"
            )

            progress.update(task2, completed=True)
            _display_critic_summary(semantic_report, oracle_report, topo_score)

            # ── Calculate composite score ──
            composite = _weighted_composite(
                semantic_report.overall_score,
                topo_score,
                oracle_report.overall_score,
                weights,
            )
            last_composite = composite
            if initial_composite is None:
                initial_composite = composite
            logger.info(
                f"[run.py] Iteration {iteration + 1} composite: {composite:.3f}"
            )
            iteration_composites.append(composite)

            # ── Convergence check ──
            if composite >= convergence_threshold:
                logger.info(
                    f"[run.py] Converged at iteration {iteration + 1} "
                    f"(composite={composite:.3f} >= {convergence_threshold})"
                )
                console.print(
                    f"[green]✓[/green] Converged at iteration {iteration + 1}: "
                    f"composite=[green]{composite:.3f}[/green]"
                )
                break

            # ── Outer-loop controller: cross-iteration stagnation handling ──
            outer_decision = outer_controller.decide(
                composite=composite,
                last_ops=last_outer_ops,
                strain_level=oracle_report.strain_level,
            )
            logger.info(
                f"[run.py] Outer controller: decision={outer_decision}, "
                f"no_improve_rounds={outer_controller.no_improve_rounds}, "
                f"best={outer_controller.best_score:.3f}"
            )

            if outer_decision == "force_regenerate":
                if regenerate_count >= MAX_REGENERATES:
                    logger.warning(
                        f"[run.py] Outer regenerate requested but max "
                        f"regenerations ({MAX_REGENERATES}) reached"
                    )
                else:
                    regenerate_count += 1
                    regen_feedback = (
                        "Outer-loop forced regeneration: low-score stagnation detected. "
                        f"composite={composite:.3f}, no_improve_rounds={outer_controller.no_improve_rounds}. "
                        "Prioritize requirement coverage and hardware feasibility. "
                        f"Oracle strain={oracle_report.strain_level}."
                    )
                    logger.info(
                        f"[run.py] Outer regeneration #{regenerate_count}: "
                        f"{regen_feedback}"
                    )
                    console.print(
                        f"[yellow]↻[/yellow] Outer regeneration #{regenerate_count}: "
                        "low-score stagnation detected"
                    )
                    spec.feedback = regen_feedback
                    task_regen = progress.add_task(
                        f"[cyan]Phase 1 (outer-regen #{regenerate_count}): "
                        f"Re-generating plan tree with controller feedback...",
                        total=None,
                    )
                    candidate = await generator.generate(spec)
                    progress.update(task_regen, completed=True)
                    outer_controller.on_regenerated()
                    last_outer_ops = ["outer_force_regenerate"]
                    node_count = _count_nodes(candidate)
                    if node_count < 30:
                        sample_quality_label = "degraded"
                        sample_quality_reason = f"small_tree:{node_count}"
                    else:
                        sample_quality_label = "non-fallback"
                        sample_quality_reason = ""
                    sample_quality_history.append(sample_quality_label)
                    console.print(
                        f"[green]✓[/green] Regenerated plan tree: "
                        f"[cyan]{node_count}[/cyan] nodes"
                    )
                    continue

            if outer_decision == "stop_no_gain":
                logger.info(
                    f"[run.py] Outer controller stop_no_gain at iteration "
                    f"{iteration + 1} (composite={composite:.3f})"
                )
                console.print(
                    f"[yellow]⚠[/yellow] Stopping early due to no gain "
                    f"(composite={composite:.3f})"
                )
                break

            # ── Phase 3: Optimizer (single step) ──
            logger.info("[run.py] Phase 3: Optimizing via gradient synthesis")
            task3 = progress.add_task(
                f"[cyan]Phase 3 {iter_label}: Optimizing via gradient synthesis...",
                total=None,
            )

            try:
                result = await optimizer.optimize(
                    candidate=candidate,
                    semantic_report=semantic_report,
                    oracle_report=oracle_report,
                    max_iterations=1,  # Single step — outer loop handles iterations
                    enable_hitl=enable_hitl,
                )

                progress.update(task3, completed=True)

                # Use the optimized candidate for next iteration
                if result.optimized_candidate is not None:
                    candidate = result.optimized_candidate

                console.print(
                    f"[green]✓[/green] Iteration {iteration + 1}: "
                    f"score [yellow]{result.old_composite_score:.3f}[/yellow] → "
                    f"[green]{result.new_composite_score:.3f}[/green] "
                    f"ops={result.applied_operations}"
                )
                last_outer_ops = list(result.applied_operations or [])
                total_action_count += len(last_outer_ops)
                low_value_action_count += sum(
                    1 for op in last_outer_ops
                    if "skipped_low_value" in str(op)
                )
                passive_action_count += sum(
                    1 for op in last_outer_ops
                    if any(k in str(op).lower() for k in ("skip", "rename", "mark_risk"))
                )

            except RegenerateRequested as regen:
                progress.update(task3, completed=True)

                if regenerate_count >= MAX_REGENERATES:
                    logger.warning(
                        f"[run.py] Max regenerations ({MAX_REGENERATES}) reached, "
                        f"continuing with current plan"
                    )
                    console.print(
                        f"[yellow]⚠[/yellow] Max regenerations reached, "
                        f"continuing with current plan"
                    )
                    continue

                regenerate_count += 1
                logger.info(
                    f"[run.py] Regeneration #{regenerate_count}: "
                    f"{regen.feedback[:100]}..."
                )
                console.print(
                    f"[yellow]↻[/yellow] Regeneration #{regenerate_count} triggered: "
                    f"{regen.feedback[:80]}..."
                )

                # Inject feedback and re-run Phase 1 (Generator)
                spec.feedback = regen.feedback
                task_regen = progress.add_task(
                    f"[cyan]Phase 1 (regen #{regenerate_count}): "
                    f"Re-generating plan tree with feedback...",
                    total=None,
                )
                candidate = await generator.generate(spec)
                progress.update(task_regen, completed=True)
                outer_controller.on_regenerated()
                last_outer_ops = ["optimizer_regenerate"]

                node_count = _count_nodes(candidate)
                if node_count < 30:
                    sample_quality_label = "degraded"
                    sample_quality_reason = f"small_tree:{node_count}"
                else:
                    sample_quality_label = "non-fallback"
                    sample_quality_reason = ""
                sample_quality_history.append(sample_quality_label)
                console.print(
                    f"[green]✓[/green] Regenerated plan tree: "
                    f"[cyan]{node_count}[/cyan] nodes"
                )
                continue  # Back to Phase 2 to re-evaluate

        # Build a fallback result if optimizer was never called (e.g., converged on first eval)
        if result is None:
            from src.agents.optimizer import OptimizationResult
            result = OptimizationResult(
                original_candidate_id=candidate.id,
                optimized_candidate_id=candidate.id,
                improvement=last_composite - (initial_composite or 0.0),
                new_composite_score=last_composite or (initial_composite or 0.0),
                old_composite_score=initial_composite or 0.0,
                convergence_detected=True,
                iterations=0,
                optimized_candidate=candidate,
            )

        console.print(
            f"\n[green]✓[/green] Optimization loop complete: "
            f"score [yellow]{initial_composite or 0:.3f}[/yellow] → "
            f"[green]{result.new_composite_score:.3f}[/green] "
            f"(total iterations: {max_iterations})"
        )

        # ============================================================
        # Phase 4: Post-Convergence Synthesis (T008.6)
        # ============================================================
        synthesis_results = {}
        if enable_synthesis:
            logger.info("[run.py] Phase 4: Generating synthesis deliverables")
            task4 = progress.add_task(
                "[cyan]Phase 4: Generating synthesis deliverables...", total=None
            )
            try:
                from src.core.synthesis_engine import SynthesisEngine
                engine = SynthesisEngine(use_llm=True)
                synthesis_results = await engine.synthesize()
                progress.update(task4, completed=True)

                deliverable_count = sum(
                    1 for v in synthesis_results.values()
                    if not str(v).startswith("ERROR")
                )
                console.print(
                    f"[green]✓[/green] Synthesis complete: "
                    f"[cyan]{deliverable_count}[/cyan] deliverables generated"
                )
                for name, path in synthesis_results.items():
                    if not str(path).startswith("ERROR"):
                        console.print(f"  - {name}: [dim]{path}[/dim]")
                    else:
                        console.print(f"  - {name}: [red]{path}[/red]")
            except Exception as e:
                progress.update(task4, completed=True)
                logger.warning(f"Synthesis phase failed (non-critical): {e}")
                console.print(f"[yellow]⚠ Synthesis skipped:[/yellow] {e}")

    # ============================================================
    # Phase 5: Build and return results
    # ============================================================
    final_decision = "ACCEPT" if result.new_composite_score >= 0.85 else "REFINE"

    output = {
        "final_score": result.new_composite_score,
        "initial_score": initial_composite or result.old_composite_score,
        "iterations": result.iterations,
        "decision": final_decision,
        "improvement": result.new_composite_score - (initial_composite or 0.0),
        "plan_id": result.optimized_candidate_id,
        "semantic_score": semantic_report.overall_score if semantic_report else 0.0,
        "oracle_score": oracle_report.overall_score if oracle_report else 0.0,
        "oracle_method": oracle_report.audit_method if oracle_report else "unknown",
        "oracle_strain": oracle_report.strain_level if oracle_report else "none",
        "topological_score": topo_score,
        "candidate_tree": candidate.to_dict(),
        "regenerate_count": regenerate_count,
        "outer_no_improve_rounds": outer_controller.no_improve_rounds,
        "outer_best_score": outer_controller.best_score,
        "sample_quality": sample_quality_label,
        "sample_quality_reason": sample_quality_reason,
        "llm_preflight": preflight,
        "meta_demand_quality": meta_eval.get("scores", {}),
        "meta_gaps": meta_eval.get("gaps", {}),
        "meta_gate_decision": meta_eval.get("decision", "warn"),
        "json_parse_stats": {
            "generator": generator.get_json_parse_stats(),
            "semantic": semantic_critic.get_json_parse_stats(),
        },
        "acceptance_window": _build_acceptance_window_stats(
            composites=iteration_composites,
            sample_quality_history=sample_quality_history,
            low_value_action_count=low_value_action_count,
            passive_action_count=passive_action_count,
            total_action_count=total_action_count,
            generator_stats=generator.get_json_parse_stats(),
            semantic_stats=semantic_critic.get_json_parse_stats(),
        ),
        "timestamp": datetime.now().isoformat(),
    }

    if synthesis_results:
        output["synthesis"] = {
            k: v for k, v in synthesis_results.items()
            if not str(v).startswith("ERROR")
        }

    return output


# ============================================================
# Helper Functions
# ============================================================

def _median(values: List[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2 == 1:
        return float(ordered[mid])
    return float((ordered[mid - 1] + ordered[mid]) / 2.0)


def _evaluate_demand_meta_quality(demand: dict) -> Dict[str, Any]:
    """Evaluate demand quality before generation and gate execution."""
    objective = demand.get("objective")
    requirements = demand.get("requirements")
    constraints = demand.get("constraints")
    eval_criteria = demand.get("evaluation_criteria")

    has_objective = bool(objective)
    has_requirements = bool(requirements)
    has_constraints = bool(constraints)
    has_eval = bool(eval_criteria)

    missing_assumptions: List[str] = []
    conflicts: List[str] = []
    clarification_questions: List[str] = []

    if not has_objective:
        missing_assumptions.append("missing_objective")
    if not has_requirements:
        missing_assumptions.append("missing_requirements")
    if not has_constraints:
        missing_assumptions.append("missing_constraints")
    if not has_eval:
        missing_assumptions.append("missing_evaluation_criteria")

    obj_str = str(objective).lower() if objective is not None else ""
    constraints_str = str(constraints).lower() if constraints is not None else ""
    if "local only" in constraints_str and "cloud" in obj_str:
        conflicts.append("objective_mentions_cloud_but_constraints_local_only")
    if "offline" in constraints_str and "web search required" in obj_str:
        conflicts.append("offline_constraint_conflicts_with_web_search_requirement")

    if not has_eval:
        clarification_questions.append("请补充可量化验收指标（性能/正确率/成本）")
    if has_requirements and isinstance(requirements, list) and len(requirements) < 2:
        clarification_questions.append("需求条目偏少，是否缺少非功能需求与边界条件？")
    if isinstance(requirements, dict) and not requirements.get("functional"):
        clarification_questions.append("请补充 functional requirements 列表")

    clarity = 0.8 if has_objective else 0.2
    completeness = (
        (0.35 if has_objective else 0.0)
        + (0.25 if has_requirements else 0.0)
        + (0.20 if has_constraints else 0.0)
        + (0.20 if has_eval else 0.0)
    )
    consistency = max(0.0, 0.9 - 0.4 * len(conflicts))
    verifiability = 0.85 if has_eval else 0.25
    feasibility = 0.75 if has_constraints else 0.4

    scores = {
        "clarity": round(clarity, 3),
        "completeness": round(min(1.0, completeness), 3),
        "consistency": round(consistency, 3),
        "verifiability": round(verifiability, 3),
        "feasibility": round(feasibility, 3),
    }
    gaps = {
        "missing_assumptions": missing_assumptions,
        "conflicts": conflicts,
        "clarification_questions": clarification_questions,
    }

    if conflicts or scores["verifiability"] < 0.2:
        decision = "block"
    elif scores["completeness"] < 0.6 or scores["verifiability"] < 0.5:
        decision = "warn"
    else:
        decision = "pass"

    return {"scores": scores, "gaps": gaps, "decision": decision}


def _build_acceptance_window_stats(
    composites: List[float],
    sample_quality_history: List[str],
    low_value_action_count: int,
    passive_action_count: int,
    total_action_count: int,
    generator_stats: Dict[str, Any],
    semantic_stats: Dict[str, Any],
) -> Dict[str, Any]:
    window = composites[-5:]
    improvements: List[float] = []
    for idx in range(1, len(window)):
        improvements.append(float(window[idx] - window[idx - 1]))
    if window:
        improvements.insert(0, 0.0)

    non_fallback_count = sum(1 for q in sample_quality_history if q == "non-fallback")
    quality_total = len(sample_quality_history)
    generator_success = float(generator_stats.get("success_rate", 0.0))
    semantic_success = float(semantic_stats.get("success_rate", 0.0))
    json_parse_success_rate = (generator_success + semantic_success) / 2.0

    return {
        "window_size": len(window),
        "median_improvement": round(_median(improvements), 6) if improvements else 0.0,
        "non_fallback_ratio": round(
            (non_fallback_count / quality_total) if quality_total > 0 else 0.0,
            6,
        ),
        "json_parse_success_rate": round(json_parse_success_rate, 6),
        "low_value_action_ratio": round(
            (low_value_action_count / total_action_count) if total_action_count > 0 else 0.0,
            6,
        ),
        "passive_action_ratio": round(
            (passive_action_count / total_action_count) if total_action_count > 0 else 0.0,
            6,
        ),
    }


def _load_demand(demand_file: Optional[Path]) -> dict:
    """Load demand specification from file or use interactive default."""
    if demand_file and demand_file.exists():
        suffix = demand_file.suffix.lower()
        with open(demand_file, 'r', encoding='utf-8') as f:
            if suffix in ('.yaml', '.yml'):
                try:
                    import yaml
                    demand = yaml.safe_load(f)
                except ImportError:
                    console.print("[yellow]⚠ PyYAML not installed, trying JSON parse[/yellow]")
                    demand = json.load(f)
            else:
                demand = json.load(f)
        console.print(f"[green]✓[/green] Loaded demand from {demand_file}")
        return demand

    # Default test demand
    console.print("[yellow]No demand file specified — using default test demand[/yellow]")
    return {
        "objective": "Build a REST API for user management",
        "constraints": ["Python Flask", "JWT Authentication", "PostgreSQL"],
        "estimated_complexity": "medium"
    }


def _resolve_env_ref(raw: str) -> str:
    """Resolve env references like env:FOO / $FOO."""
    value = str(raw or "").strip()
    if value.startswith("env:"):
        return os.getenv(value[4:], "")
    if value.startswith("$"):
        return os.getenv(value[1:], "")
    return value


def _probe_llm_base(api_base: str, api_key: str, timeout_sec: float = 8.0) -> Dict[str, Any]:
    """Probe LLM endpoint health via /models."""
    try:
        requests = __import__("requests")
    except Exception as e:
        return {"ok": False, "status": "no_requests", "error": str(e)}

    base = str(api_base or "").rstrip("/")
    if not base:
        return {"ok": False, "status": "missing_api_base"}
    if not api_key:
        return {"ok": False, "status": "missing_api_key"}

    url = f"{base}/models"
    t0 = time.time()
    try:
        resp = requests.get(
            url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout_sec,
        )
        latency_ms = round((time.time() - t0) * 1000, 1)
        status_code = int(resp.status_code)
        return {
            "ok": status_code == 200,
            "status_code": status_code,
            "latency_ms": latency_ms,
            "url": url,
        }
    except Exception as e:
        return {
            "ok": False,
            "status": "request_error",
            "error": f"{type(e).__name__}: {e}",
            "url": url,
        }


def _run_llm_preflight_checks() -> Dict[str, Any]:
    """
    Preflight check for key agent LLM routes before acceptance runs.
    Records endpoint reachability/auth/model config status for observability.
    """
    cfg_path = Path("config/default.yaml")
    if not cfg_path.exists():
        return {}

    try:
        import yaml
    except Exception as e:
        return {"summary": {"ok_count": 0, "total": 0}, "error": f"yaml_import_failed:{e}"}

    try:
        raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    except Exception as e:
        return {"summary": {"ok_count": 0, "total": 0}, "error": f"yaml_parse_failed:{e}"}

    agents_cfg = (raw.get("agents", {}) or {})
    tracked_agents = ("generator", "critic_semantic", "optimizer")
    report: Dict[str, Any] = {"agents": {}}
    ok_count = 0
    total = 0
    cache: Dict[str, Dict[str, Any]] = {}

    for agent_name in tracked_agents:
        llm = ((agents_cfg.get(agent_name, {}) or {}).get("llm", {}) or {})
        api_base = str(llm.get("api_base", "")).strip()
        model = str(llm.get("model", "")).strip()
        api_key = _resolve_env_ref(str(llm.get("api_key", "")).strip())
        probe_key = f"{api_base}|{bool(api_key)}"
        if probe_key not in cache:
            cache[probe_key] = _probe_llm_base(api_base, api_key)
        probe = dict(cache[probe_key])
        probe["model"] = model
        report["agents"][agent_name] = probe
        total += 1
        if probe.get("ok"):
            ok_count += 1

    report["summary"] = {"ok_count": ok_count, "total": total}
    return report


def _build_generation_spec(demand: dict) -> GenerationSpec:
    """
    Convert a demand dict into a GenerationSpec for the Generator.

    v4.0.1: Supports both flat and rich (template-based) demand formats.

    Flat format (legacy):
        {"objective": "Build ...", "constraints": ["Python"], ...}

    Rich format (demand_template.yaml):
        {"metadata": {...}, "objective": {"primary": "...", "secondary": [...]},
         "constraints": {"technical": [...], "resources": {...}},
         "requirements": {"functional": [...], "non_functional": {...}},
         "evaluation_criteria": {...}, ...}
    """
    # ── Extract objective (flat str or nested dict) ──
    raw_obj = demand.get("objective", "Unknown objective")
    if isinstance(raw_obj, dict):
        objective_str = str(raw_obj.get("primary", "Unknown objective"))
    else:
        objective_str = str(raw_obj)

    # ── Build demand_text for Generator LLM ──
    demand_parts: list[str] = []

    # Primary objective
    demand_parts.append(f"Objective: {objective_str}")

    # Secondary objectives
    if isinstance(raw_obj, dict):
        for sec in raw_obj.get("secondary", []):
            demand_parts.append(f"  - {sec}")

    # Success criteria
    if isinstance(raw_obj, dict):
        for sc in raw_obj.get("success_criteria", []):
            if isinstance(sc, dict):
                prio = sc.get("priority", "medium").upper()
                demand_parts.append(
                    f"  [{prio}] {sc.get('metric', '')}: {sc.get('target', '')}"
                )

    # ── Constraints (flat list or nested dict) ──
    raw_constraints = demand.get("constraints", [])
    if isinstance(raw_constraints, dict):
        # Rich format: constraints.technical / constraints.resources
        tech_constraints = raw_constraints.get("technical", [])
        for tc in tech_constraints:
            if isinstance(tc, dict):
                mandatory = " [MANDATORY]" if tc.get("mandatory") else ""
                demand_parts.append(
                    f"Hardware/Tech: {tc.get('description', '')}{mandatory}"
                )
            else:
                demand_parts.append(f"Constraint: {tc}")
        res = raw_constraints.get("resources", {})
        if isinstance(res, dict):
            if res.get("timeline"):
                demand_parts.append(f"Timeline: {res['timeline']}")
            if res.get("budget"):
                demand_parts.append(f"Budget: {res['budget']}")
    elif isinstance(raw_constraints, list):
        if raw_constraints:
            demand_parts.append(
                f"Constraints: {', '.join(str(c) for c in raw_constraints)}"
            )
    elif raw_constraints:
        demand_parts.append(f"Constraints: {raw_constraints}")

    # ── Complexity ──
    complexity = demand.get("estimated_complexity", "medium")
    # Infer from rich format if not explicit
    prefs = demand.get("preferences", {})
    if isinstance(prefs, dict):
        opt = prefs.get("optimization", {})
        if isinstance(opt, dict) and opt.get("approach"):
            complexity = opt["approach"]  # "aggressive"/"balanced"/"conservative"
    demand_parts.append(f"Complexity: {complexity}")

    # ── Requirements (flat list or nested dict with functional/non_functional) ──
    raw_reqs = demand.get("requirements", [])
    if isinstance(raw_reqs, dict):
        functional = raw_reqs.get("functional", [])
        if functional:
            demand_parts.append("Requirements:")
            for fr in functional:
                if isinstance(fr, dict):
                    prio = fr.get("priority", "medium").upper()
                    fr_id = fr.get("id", "?")
                    demand_parts.append(
                        f"  {fr_id} [{prio}]: {fr.get('name', '')} — {fr.get('description', '')}"
                    )
                    for ac in fr.get("acceptance_criteria", []):
                        demand_parts.append(f"    ✓ {ac}")
        nf = raw_reqs.get("non_functional", {})
        if isinstance(nf, dict):
            for nf_key in ("performance", "security", "scalability", "reliability"):
                nf_items = nf.get(nf_key, [])
                if isinstance(nf_items, list):
                    for item in nf_items:
                        if isinstance(item, dict):
                            demand_parts.append(
                                f"  [NFR-{nf_key.upper()}] "
                                f"{item.get('metric', item.get('requirement', ''))}: "
                                f"{item.get('target', '')}"
                            )
    elif isinstance(raw_reqs, list):
        for r in raw_reqs:
            demand_parts.append(f"Requirement: {r}")
    elif raw_reqs:
        demand_parts.append(f"Requirements: {raw_reqs}")

    # ── Context (flat or nested) ──
    raw_context = demand.get("context", {})
    if isinstance(raw_context, dict):
        cs = raw_context.get("current_state", {})
        if isinstance(cs, dict):
            if cs.get("description"):
                demand_parts.append(f"Current State: {cs['description']}")
            for pp in cs.get("pain_points", []):
                demand_parts.append(f"  Pain Point: {pp}")
        ds = raw_context.get("desired_state", {})
        if isinstance(ds, dict) and ds.get("description"):
            demand_parts.append(f"Desired State: {ds['description']}")
    elif raw_context:
        demand_parts.append(f"Context: {raw_context}")

    # ── Additional info / notes ──
    additional = demand.get("additional_info", {})
    if isinstance(additional, dict):
        notes = additional.get("notes", "")
        if notes:
            demand_parts.append(f"Notes: {notes}")
    elif demand.get("notes"):
        demand_parts.append(f"Notes: {demand['notes']}")

    demand_text = "\n".join(demand_parts)

    # ── max_depth / max_nodes ──
    complexity_depth_map = {"low": 3, "medium": 5, "high": 7, "balanced": 5}
    max_depth = demand.get("max_depth", complexity_depth_map.get(complexity, 5))
    max_iter_pref = (
        prefs.get("optimization", {}).get("max_iterations")
        if isinstance(prefs, dict) else None
    )

    # ── Build context with evaluation criteria hint ──
    context: dict[str, Any] = {"original_demand": demand}

    eval_criteria = demand.get("evaluation_criteria", {})
    if eval_criteria:
        context["evaluation_criteria"] = eval_criteria
        context["evaluation_hint"] = (
            "CRITICAL: Your plan will be evaluated on these weighted dimensions. "
            f"Oracle (hardware feasibility) weight={eval_criteria.get('oracle', {}).get('weight', 0.25)}. "
            f"Semantic (requirements coverage) weight={eval_criteria.get('semantic', {}).get('weight', 0.35)}. "
            "Ensure every technology choice explicitly considers the hardware constraints."
        )

    return GenerationSpec(
        problem_type=demand.get("problem_type", "software_development"),
        root_name=objective_str[:80],
        max_depth=max_depth,
        max_nodes=demand.get("max_nodes", 100),
        demand_text=demand_text,
        constraints=demand.get("constraints_dict", {}),
        context=context,
    )


def _extract_evaluation_weights(demand: dict) -> Optional[Dict[str, float]]:
    """
    Extract evaluation_criteria weights from a rich demand spec.

    v4.0.1: Allows demand files to override the default hardcoded weights.

    Returns:
        Dict with 'semantic', 'topological', 'oracle' keys, or None if not present.
    """
    ec = demand.get("evaluation_criteria")
    if not isinstance(ec, dict):
        return None

    weights = {}
    for key in ("semantic", "topological", "oracle"):
        section = ec.get(key)
        if isinstance(section, dict) and "weight" in section:
            try:
                w = float(section["weight"])
                if 0.0 <= w <= 1.0:
                    weights[key] = w
            except (ValueError, TypeError):
                pass

    if len(weights) == 3:
        return weights
    return None


def _load_plan_tree() -> Optional[dict]:
    """Load plan_tree.json for Oracle Critic context."""
    plan_tree_path = Path("plan_tree.json")
    if plan_tree_path.exists():
        try:
            with open(plan_tree_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load plan_tree.json: {e}")
    return None


def _run_galois_check(candidate: CandidateNode) -> float:
    """
    Run Galois topological check on the candidate tree.

    Returns a topological score between 0.0 and 1.0.
    """
    try:
        from src.utils.galois_checker import GaloisChecker
        checker = GaloisChecker()

        # Convert candidate tree to a simple task list format
        tasks = _candidate_to_task_list(candidate)
        if not tasks:
            return 0.5  # No tasks to check

        # Run the checker on the task structure
        result = checker.check_topology(tasks)
        if result and hasattr(result, 'severity'):
            # Convert severity (0=clean, 1=critical) to score (1=clean, 0=critical)
            return max(0.0, 1.0 - result.severity)
        return 0.7  # Default score if checker returns unexpected format
    except Exception as e:
        logger.debug(f"Galois check skipped: {e}")
        return 0.7  # Default fallback


def _candidate_to_task_list(node: CandidateNode, parent_id: str = "") -> list:
    """Convert CandidateNode tree to flat task list for Galois checker."""
    tasks = []
    task = {
        "id": node.id,
        "name": node.name,
        "dependencies": [parent_id] if parent_id else [],
        "status": "pending"
    }
    tasks.append(task)
    for child in node.children:
        tasks.extend(_candidate_to_task_list(child, parent_id=node.id))
    return tasks


def _count_nodes(node: CandidateNode) -> int:
    """Count total nodes in a CandidateNode tree."""
    count = 1
    for child in node.children:
        count += _count_nodes(child)
    return count


def _weighted_composite(
    semantic: float,
    topological: float,
    oracle: float,
    weights: GradientWeights,
) -> float:
    """
    Calculate weighted composite score from individual critic scores.

    Uses the same weighting as OptimizerAgent._calculate_composite()
    to ensure consistency between run.py's convergence check and the
    Optimizer's internal scoring.
    """
    w = weights.normalize()
    return semantic * w.semantic + topological * w.topological + oracle * w.oracle


def _display_critic_summary(
    semantic: SemanticReport,
    oracle: OracleReport,
    topo_score: float
):
    """Display a rich summary table of critic evaluations."""
    table = Table(title="Critic Evaluation Summary", show_header=True)
    table.add_column("Critic", style="cyan")
    table.add_column("Score", style="yellow", justify="center")
    table.add_column("Details", style="white")

    # Semantic
    sem_detail = (
        f"Structure={semantic.structural_score:.2f}, "
        f"Naming={semantic.naming_score:.2f}, "
        f"Consistency={semantic.consistency_score:.2f}"
    )
    if semantic.audit_method == "hybrid":
        sem_detail += (
            f" | LLM: cov={semantic.llm_coverage_score:.2f}, "
            f"coh={semantic.llm_coherence_score:.2f}"
        )
    if semantic.violations:
        sem_detail += f" | {len(semantic.violations)} violations"
    table.add_row("Semantic", f"{semantic.overall_score:.3f}", sem_detail)

    # Oracle
    oracle_detail = f"Method={oracle.audit_method}"
    if oracle.strain_level and oracle.strain_level != "none":
        oracle_detail += f", HW Strain={oracle.strain_level} ({oracle.max_strain_ratio:.1f}x)"
    if oracle.tech_audit_findings:
        oracle_detail += f" | {len(oracle.tech_audit_findings)} findings"
    table.add_row("Oracle", f"{oracle.overall_score:.3f}", oracle_detail)

    # Topological
    table.add_row("Topological", f"{topo_score:.3f}", "Galois DAG check")

    # Composite
    composite = (
        semantic.overall_score * 0.35 +
        topo_score * 0.40 +
        oracle.overall_score * 0.25
    )
    table.add_row(
        "[bold]Composite[/bold]",
        f"[bold]{composite:.3f}[/bold]",
        "Weighted: sem×0.35 + topo×0.40 + oracle×0.25"
    )

    console.print()
    console.print(table)


@run_app.command("test")
def run_test():
    """
    Run a quick system test without HITL.
    """
    console.print("\n[bold cyan]Quick System Test[/bold cyan]\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Running system tests...", total=None)

        # Import and run basic tests
        from tests.test_basic import BasicTest

        test_suite = BasicTest()
        success = test_suite.run_all_tests()

        progress.update(task, completed=True)

        if success:
            console.print("\n[bold green]✓ All tests passed[/bold green]")
        else:
            console.print("\n[bold red]✗ Some tests failed[/bold red]")
            raise typer.Exit(code=1)


def register_run_command(main_app: typer.Typer):
    """Register run command to main app."""
    main_app.add_typer(run_app, name="run")
