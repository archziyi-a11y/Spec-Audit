#!/usr/bin/env python3
"""
Prometheus CLI Entry Point
Executable script for running Prometheus from command line.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.cli.main import cli_main

if __name__ == "__main__":
    cli_main()
