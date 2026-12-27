"""Load the student's starter.py, or the reference solution when SOLUTION=1."""
import importlib.util
import os
import sys
from pathlib import Path


def load(folder: Path):
    folder = Path(folder)
    sys.path.insert(0, str(folder))  # so that both files can import the project's helpers
    use_solution = os.environ.get("SOLUTION") == "1"
    path = folder / ("solution/solution.py" if use_solution else "starter.py")
    spec = importlib.util.spec_from_file_location(f"work_{folder.name[:2]}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
