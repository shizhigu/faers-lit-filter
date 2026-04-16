"""Example: reproduce Figure 2 of the paper (signal reduction bars).

Minimum working example. Uses the hard-coded MDL and control data from
the paper. To re-compute from scratch, run the full pipeline first
(see docs/METHODOLOGY.md).

Usage:
    python examples/reproduce_figure2.py
"""
import sys
from pathlib import Path

# Allow running without install
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.plotting.make_figures import figure2_signal_reduction


def main():
    figure2_signal_reduction()
    print("Figure 2 written to paper/figures/fig2_signal_reduction.pdf")


if __name__ == "__main__":
    main()
