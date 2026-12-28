"""Make the sandbox modules importable as top-level modules for the sprint tests."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
for p in (str(HERE), str(WORKSPACE)):
    if p not in sys.path:
        sys.path.insert(0, p)
