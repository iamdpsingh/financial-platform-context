"""Compatibility entry point for the consolidated all-component verifier."""

import runpy
from pathlib import Path

if __name__ == "__main__":
    runpy.run_path(
        str(Path(__file__).resolve().parents[3] / "tools/verify_components.py"), run_name="__main__"
    )
