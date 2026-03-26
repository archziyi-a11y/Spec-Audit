"""
Galois Checker: 拓扑审计工具
基于 NetworkX 实现有向无环图 (DAG) 验证和拓扑梯度计算

核心功能：
1. 检测任务依赖中的逻辑死循环 (cycles)
2. 检测无前置依赖的孤立任务 (orphans)
3. 检测悬空引用 — 依赖列表中引用了不存在的任务ID (dangling references)
4. 检测分形层级跳跃 — 子节点 level 与父节点不连续 (level inconsistency)
5. 生成结构化的"硬梯度"反馈，用于反向传播给 Generator

架构定位：执行层 -> 拓扑审计模块
"""

import json
import networkx as nx
from pathlib import Path
from typing import Any, List, Dict, Tuple, Optional
from pydantic import BaseModel, Field, field_validator


# ============= Pydantic 数据模型 (分形树数据校验) =============

class TaskNode(BaseModel):
    """任务节点数据模型
    
    v4.0 (T008.3): Added intent anchoring fields:
      - rationale: Why this task/technology was chosen
      - origin_action_id: Session log action ID that triggered this task
      - dev_guidance: Hardware-specific CLI params / deployment hints
    """
    id: str = Field(..., description="唯一任务标识符")
    name: str = Field(..., description="任务名称")
    description: str = Field(default="", description="任务描述")
    status: str = Field(..., description="任务状态: pending/active/completed/blocked")
    granularity_level: int = Field(..., ge=0, description="颗粒度层级 (0=顶层)")
    dependencies: List[str] = Field(default_factory=list, description="前置依赖任务ID列表")
    subtasks: List['TaskNode'] = Field(default_factory=list, description="子任务列表 (分形递归)")
    # v4.0 Intent Anchoring (optional for backward compatibility)
    rationale: Optional[str] = Field(default=None, description="为什么选择此技术/方案的理由")
    origin_action_id: Optional[str] = Field(default=None, description="触发此任务的 Session Log action ID")
    dev_guidance: Optional[str] = Field(default=None, description="硬件适配 CLI 参数 / 部署建议")

    @field_validator('status')
    @classmethod
    def validate_status(cls, v):
        valid_statuses = {'pending', 'active', 'completed', 'blocked', 'failed'}
        if v not in valid_statuses:
            raise ValueError(f"Invalid status: {v}. Must be one of {valid_statuses}")
        return v


class PlanTreeMeta(BaseModel):
    """计划树元数据"""
    version: str
    current_iteration: int = Field(ge=0)
    max_iterations: int = Field(gt=0)
    convergence_threshold: float = Field(ge=0.0, le=1.0)
    objective: str
    status: str


class PlanTree(BaseModel):
    """完整计划树 (分形JSON根节点)"""
    meta: PlanTreeMeta
    structure: List[TaskNode]
    gradients: Dict[str, List] = Field(default_factory=dict)
    audit_history: List[Dict] = Field(default_factory=list)
    human_interventions: List[Dict] = Field(default_factory=list)


# ============= Galois Checker 核心逻辑 =============

class GaloisChecker:
    """拓扑审计器 - 基于 NetworkX 的 DAG 校验"""

    def __init__(self, plan_tree_path: str = "plan_tree.json"):
        self.plan_tree_path = Path(plan_tree_path)
        self.graph: Optional[nx.DiGraph] = None
        self.plan_tree: Optional[PlanTree] = None

    def load_plan_tree(self) -> PlanTree:
        """加载并验证计划树 JSON"""
        if not self.plan_tree_path.exists():
            raise FileNotFoundError(f"Plan tree not found: {self.plan_tree_path}")

        with open(self.plan_tree_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 使用 Pydantic 进行严格的数据校验
        self.plan_tree = PlanTree(**data)
        return self.plan_tree

    def build_dependency_graph(self) -> nx.DiGraph:
        """
        构建任务依赖图 (支持分形递归)

        v4.0.1: 新增预扫描阶段，收集全部合法 ID 集合，
        防止 nx.add_edge 为不存在的 dep_id 静默创建幽灵节点。
        悬空引用信息存储在 self._dangling_references 中。
        层级不一致信息存储在 self._level_inconsistencies 中。
        """
        G = nx.DiGraph()

        # ── Phase 0: 预扫描 — 收集所有合法 task ID ──
        all_valid_ids: set = set()
        self._dangling_references: List[Dict[str, str]] = []
        self._level_inconsistencies: List[Dict[str, Any]] = []

        def _collect_ids(tasks: List[TaskNode]):
            for task in tasks:
                all_valid_ids.add(task.id)
                if task.subtasks:
                    _collect_ids(task.subtasks)

        _collect_ids(self.plan_tree.structure)

        # ── Phase 1: 递归建图 + 校验 ──
        def add_nodes_recursively(
            tasks: List[TaskNode],
            parent_id: Optional[str] = None,
            parent_level: Optional[int] = None
        ):
            """递归添加任务节点和依赖边"""
            for task in tasks:
                # 添加节点
                G.add_node(
                    task.id,
                    name=task.name,
                    status=task.status,
                    level=task.granularity_level,
                    parent=parent_id
                )

                # ── 建议 3: 分形层级一致性检查 ──
                if parent_level is not None:
                    expected_level = parent_level + 1
                    if task.granularity_level != expected_level:
                        self._level_inconsistencies.append({
                            "task_id": task.id,
                            "task_name": task.name,
                            "parent_id": parent_id,
                            "expected_level": expected_level,
                            "actual_level": task.granularity_level,
                        })

                # 添加依赖边 (dependency -> task)
                for dep_id in task.dependencies:
                    # ── 建议 2: 依赖存在性校验 ──
                    if dep_id not in all_valid_ids:
                        self._dangling_references.append({
                            "source_task_id": task.id,
                            "source_task_name": task.name,
                            "missing_dep_id": dep_id,
                        })
                        # 不执行 add_edge，防止创建幽灵节点
                        continue
                    G.add_edge(dep_id, task.id)

                # 递归处理子任务 (分形特性)
                if task.subtasks:
                    add_nodes_recursively(
                        task.subtasks,
                        parent_id=task.id,
                        parent_level=task.granularity_level
                    )

        add_nodes_recursively(self.plan_tree.structure, parent_level=None)
        self.graph = G
        return G

    def check_cycles(self) -> Tuple[bool, List[List[str]]]:
        """
        检测逻辑死循环 (环形依赖)

        Returns:
            (has_cycles, cycle_list): 是否存在环，以及所有环的列表
        """
        if self.graph is None:
            raise RuntimeError("Graph not built. Call build_dependency_graph() first.")

        try:
            cycles = list(nx.simple_cycles(self.graph))
            has_cycles = len(cycles) > 0
            return has_cycles, cycles
        except Exception as e:
            return False, []

    def check_orphans(self) -> List[str]:
        """
        检测孤立任务 (无前置依赖且不是根节点)

        注意：这里的"孤立"指没有任何依赖关系的非顶层任务，
        在实际系统中可能是合理的起始任务。

        Returns:
            orphan_ids: 孤立任务的ID列表
        """
        if self.graph is None:
            raise RuntimeError("Graph not built. Call build_dependency_graph() first.")

        orphans = []
        for node_id in self.graph.nodes():
            node_data = self.graph.nodes[node_id]
            # 检查：没有前驱节点 + 不是顶层节点 + 有父节点
            if (self.graph.in_degree(node_id) == 0 and
                node_data.get('level', 0) > 0 and
                node_data.get('parent') is not None):
                orphans.append(node_id)

        return orphans

    def check_dangling_references(self) -> List[Dict[str, str]]:
        """
        检测悬空依赖引用 (dependency ID 指向不存在的任务)

        v4.0.1: 在 build_dependency_graph 预扫描阶段已收集，
        此方法返回缓存的检测结果。

        Returns:
            dangling_refs: 悬空引用列表，每项包含:
                - source_task_id: 引用方任务 ID
                - source_task_name: 引用方任务名称
                - missing_dep_id: 不存在的依赖 ID
        """
        if self.graph is None:
            raise RuntimeError("Graph not built. Call build_dependency_graph() first.")
        return self._dangling_references

    def check_level_consistency(self) -> List[Dict[str, Any]]:
        """
        检测分形层级跳跃 (子节点 level ≠ 父节点 level + 1)

        v4.0.1: 在 build_dependency_graph 递归阶段已收集，
        此方法返回缓存的检测结果。

        Returns:
            inconsistencies: 层级不一致列表，每项包含:
                - task_id: 问题任务 ID
                - task_name: 问题任务名称
                - parent_id: 父节点 ID
                - expected_level: 期望层级
                - actual_level: 实际层级
        """
        if self.graph is None:
            raise RuntimeError("Graph not built. Call build_dependency_graph() first.")
        return self._level_inconsistencies

    def check_unreachable_nodes(self) -> List[str]:
        """检测不可达节点 (从根节点无法到达的任务)"""
        if self.graph is None:
            raise RuntimeError("Graph not built. Call build_dependency_graph() first.")

        # 找到所有根节点 (in_degree == 0)
        root_nodes = [n for n in self.graph.nodes() if self.graph.in_degree(n) == 0]

        if not root_nodes:
            return list(self.graph.nodes())  # 如果没有根节点，所有节点都不可达

        # 从根节点进行可达性分析
        reachable = set()
        for root in root_nodes:
            reachable.update(nx.descendants(self.graph, root))
            reachable.add(root)

        all_nodes = set(self.graph.nodes())
        unreachable = list(all_nodes - reachable)

        return unreachable

    def compute_topological_gradient(self) -> Dict:
        """
        计算拓扑梯度 (硬约束反馈)

        Returns:
            gradient: 结构化的梯度报告，包含：
                - violations: 违反拓扑约束的详细信息
                - severity: 严重程度评分 (0-1)
                - recommendations: 修复建议

        v4.0.1: 新增 dangling_reference 和 level_inconsistency 两类违规检测
        """
        has_cycles, cycles = self.check_cycles()
        orphans = self.check_orphans()
        unreachable = self.check_unreachable_nodes()
        dangling = self.check_dangling_references()
        level_issues = self.check_level_consistency()

        violations = []

        # 环形依赖检测
        if has_cycles:
            for cycle in cycles:
                violations.append({
                    "type": "circular_dependency",
                    "severity": 1.0,  # 最高严重度
                    "nodes": cycle,
                    "message": f"Circular dependency detected: {' -> '.join(cycle + [cycle[0]])}"
                })

        # ── 悬空引用检测 (v4.0.1) ──
        if dangling:
            affected_ids = list({d['source_task_id'] for d in dangling})
            missing_ids = list({d['missing_dep_id'] for d in dangling})
            violations.append({
                "type": "dangling_reference",
                "severity": 0.9,  # 接近循环依赖级别 — 数据损坏
                "nodes": affected_ids,
                "details": dangling,
                "message": (
                    f"Dangling dependency references: {len(dangling)} ref(s) "
                    f"point to non-existent ID(s) {missing_ids}"
                )
            })

        # 孤立任务检测
        if orphans:
            violations.append({
                "type": "orphaned_tasks",
                "severity": 0.3,  # 低严重度 (可能是合理的起始任务)
                "nodes": orphans,
                "message": f"Orphaned non-root tasks: {', '.join(orphans)}"
            })

        # 不可达任务检测
        if unreachable:
            violations.append({
                "type": "unreachable_tasks",
                "severity": 0.8,  # 高严重度
                "nodes": unreachable,
                "message": f"Unreachable tasks from root: {', '.join(unreachable)}"
            })

        # ── 层级不一致检测 (v4.0.1) ──
        if level_issues:
            affected_ids = [li['task_id'] for li in level_issues]
            violations.append({
                "type": "level_inconsistency",
                "severity": 0.4,  # 结构瑕疵，不致命
                "nodes": affected_ids,
                "details": level_issues,
                "message": (
                    f"Fractal level jumps: {len(level_issues)} task(s) "
                    f"have granularity_level mismatched with parent+1"
                )
            })

        # 计算综合严重度
        overall_severity = max([v['severity'] for v in violations], default=0.0)

        gradient = {
            "timestamp": self.plan_tree.meta.current_iteration,
            "violations": violations,
            "severity": overall_severity,
            "is_valid_dag": not has_cycles,
            "recommendations": self._generate_recommendations(violations)
        }

        return gradient

    def _generate_recommendations(self, violations: List[Dict]) -> List[str]:
        """根据违规情况生成修复建议"""
        recommendations = []

        for v in violations:
            if v['type'] == 'circular_dependency':
                cycle_str = ' -> '.join(v['nodes'])
                recommendations.append(
                    f"CRITICAL: Break circular dependency by removing one edge in: {cycle_str}"
                )

            elif v['type'] == 'dangling_reference':
                for detail in v.get('details', []):
                    recommendations.append(
                        f"SEVERE: Task '{detail['source_task_id']}' references non-existent "
                        f"dependency '{detail['missing_dep_id']}' — remove the reference or "
                        f"create the missing task"
                    )

            elif v['type'] == 'unreachable_tasks':
                recommendations.append(
                    f"Add dependencies to connect tasks {v['nodes']} to the main graph"
                )

            elif v['type'] == 'orphaned_tasks':
                recommendations.append(
                    f"Review orphaned tasks {v['nodes']} - consider adding dependencies or merging to parent"
                )

            elif v['type'] == 'level_inconsistency':
                for detail in v.get('details', []):
                    recommendations.append(
                        f"FIX: Task '{detail['task_id']}' under parent '{detail['parent_id']}' "
                        f"has level={detail['actual_level']} but expected level={detail['expected_level']} "
                        f"— adjust granularity_level to maintain fractal consistency"
                    )

        return recommendations

    def audit(self) -> Dict:
        """
        执行完整的拓扑审计

        Returns:
            audit_report: 包含拓扑梯度和图统计信息的完整报告
        """
        self.load_plan_tree()
        self.build_dependency_graph()
        gradient = self.compute_topological_gradient()

        # 添加图统计信息
        gradient['graph_stats'] = {
            'total_nodes': self.graph.number_of_nodes(),
            'total_edges': self.graph.number_of_edges(),
            'max_depth': max([data.get('level', 0) for _, data in self.graph.nodes(data=True)], default=0),
            'is_dag': nx.is_directed_acyclic_graph(self.graph)
        }

        return gradient

    def report(self, gradient: Optional[Dict] = None) -> str:
        """
        生成人类可读的审计报告

        Args:
            gradient: 拓扑梯度字典 (如果为None则执行新的审计)

        Returns:
            formatted_report: 格式化的文本报告
        """
        if gradient is None:
            gradient = self.audit()

        lines = []
        lines.append("=" * 60)
        lines.append("GALOIS TOPOLOGY AUDIT REPORT")
        lines.append("=" * 60)
        lines.append(f"Iteration: {gradient['timestamp']}")
        lines.append(f"Overall Severity: {gradient['severity']:.2f} (0.0=clean, 1.0=critical)")
        lines.append(f"Valid DAG: {'[OK] YES' if gradient['is_valid_dag'] else '[!!] NO'}")
        lines.append("")

        # 图统计
        stats = gradient['graph_stats']
        lines.append("Graph Statistics:")
        lines.append(f"  - Total Nodes: {stats['total_nodes']}")
        lines.append(f"  - Total Edges: {stats['total_edges']}")
        lines.append(f"  - Max Depth: {stats['max_depth']}")
        lines.append(f"  - Is DAG: {stats['is_dag']}")
        lines.append("")

        # 违规详情
        if gradient['violations']:
            lines.append("Violations Detected:")
            for i, v in enumerate(gradient['violations'], 1):
                lines.append(f"\n  [{i}] {v['type'].upper()} (severity: {v['severity']})")
                lines.append(f"      {v['message']}")
                lines.append(f"      Affected nodes: {v['nodes']}")
                # v4.0.1: 展示悬空引用和层级不一致的详细信息
                if 'details' in v:
                    for detail in v['details']:
                        if v['type'] == 'dangling_reference':
                            lines.append(
                                f"        → {detail['source_task_id']} depends on "
                                f"'{detail['missing_dep_id']}' (NOT FOUND)"
                            )
                        elif v['type'] == 'level_inconsistency':
                            lines.append(
                                f"        → {detail['task_id']} under {detail['parent_id']}: "
                                f"actual={detail['actual_level']}, expected={detail['expected_level']}"
                            )
        else:
            lines.append("[OK] No violations detected - topology is clean")

        # 修复建议
        if gradient['recommendations']:
            lines.append("\nRecommendations:")
            for i, rec in enumerate(gradient['recommendations'], 1):
                lines.append(f"  {i}. {rec}")

        lines.append("\n" + "=" * 60)

        return "\n".join(lines)


# ============= CLI 入口 (用于独立测试) =============

def main():
    """命令行入口 - 用于测试"""
    import sys

    # 支持自定义路径
    path = sys.argv[1] if len(sys.argv) > 1 else "plan_tree.json"

    try:
        checker = GaloisChecker(path)
        gradient = checker.audit()
        report = checker.report(gradient)

        print(report)

        # 如果存在严重违规，返回非零退出码
        exit_code = 1 if gradient['severity'] > 0.5 else 0
        sys.exit(exit_code)

    except Exception as e:
        print(f"[ERROR] Galois Checker failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(2)


if __name__ == "__main__":
    main()
