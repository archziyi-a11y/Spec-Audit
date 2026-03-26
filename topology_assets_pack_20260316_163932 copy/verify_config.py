#!/usr/bin/env python3
"""
Quick configuration verification script.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core.config_loader import get_config

def main():
    print("Loading Prometheus configuration...")

    try:
        # Load default config
        config = get_config(environment="default")

        print(f"[OK] Configuration loaded successfully")
        print(f"  Version: {config.version}")
        print(f"  System: {config.system.get('name')}")

        # Check gradient weights
        weights = config.get_gradient_weights()
        print(f"\n[OK] Gradient Weights (normalized):")
        print(f"  Semantic: {weights.semantic:.3f}")
        print(f"  Topological: {weights.topological:.3f}")
        print(f"  Oracle: {weights.oracle:.3f}")
        print(f"  Total: {weights.semantic + weights.topological + weights.oracle:.3f}")

        # Check optimization
        opt = config.get_optimization_config()
        print(f"\n[OK] Optimization:")
        print(f"  Max Iterations: {opt.max_iterations}")
        print(f"  Convergence: {opt.convergence_threshold:.2f}")

        # Check HITL
        hitl = config.get_hitl_config()
        print(f"\n[OK] HITL:")
        print(f"  Enabled: {hitl.enabled}")
        print(f"  Timeout: {hitl.timeout_seconds}s")

        print("\n[SUCCESS] Configuration system is working")
        return 0

    except Exception as e:
        print(f"\n[ERROR] Configuration failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
