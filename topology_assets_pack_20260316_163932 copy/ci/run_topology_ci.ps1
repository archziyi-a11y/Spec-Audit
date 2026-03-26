param(
    [string]$PlanTreePath = "plan_tree.json"
)

$ErrorActionPreference = "Stop"

Write-Host "[CI] Install dependencies..."
python -m pip install -r "requirements.txt"

Write-Host "[CI] Run topology-focused tests..."
python -m pytest "tests/test_basic.py" "tests/test_integration.py" "tests/test_e2e_flow.py" "tests/test_fixture_matrix.py" "tests/test_sarif_stability.py" "tests/test_governance_rules.py" -q

Write-Host "[CI] Run fixture matrix summary..."
python -m scripts.run_fixture_matrix --fixtures-dir "fixtures/plan_trees" --output "reports/fixture-matrix-summary.json"

if (Test-Path $PlanTreePath) {
    Write-Host "[CI] Run topology gate audit..."
    python -m src.topology_gate "$PlanTreePath" --format json --output "reports/topology-gate-result.json" --sarif-output "reports/topology-gate.sarif" --metrics-output "reports/metrics/topology-gate-metrics.json" --warn-as-pass

    $result = Get-Content "reports/topology-gate-result.json" -Raw | ConvertFrom-Json
    Write-Host ("[CI] Gate decision: {0}; policy_version: {1}; reason: {2}" -f $result.gate_decision, $result.policy_version, $result.decision_reason)
    if ($result.gate_decision -eq "block") {
        throw "[CI] Topology Gate block decision. Pipeline must stop."
    }
    if ($result.gate_decision -eq "warn") {
        Write-Warning "[CI] Warn decision accepted in 48h observation window."
    }
} else {
    Write-Host "[CI] No plan_tree found. Run topology gate help smoke..."
    python -m src.topology_gate --help
}

Write-Host "[CI] Topology CI checks passed."
