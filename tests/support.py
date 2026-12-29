"""Helpers shared by the test runner and the per-lab tests in labs/*/test_lab.py."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from linux_practice_labs import state
from linux_practice_labs.labs import lab_folders


def current() -> dict:
    payload = state.load_current()
    if not payload:
        raise RuntimeError("no active lab")
    return payload


def load_test_module(folder: Path):
    name = "lpl_test_" + "".join(ch if ch.isalnum() else "_" for ch in folder.name)
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, folder / "test_lab.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {folder / 'test_lab.py'}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_solvers() -> dict:
    """Map each lab id to the solve() function in its folder's test_lab.py."""
    from linux_practice_labs.labs import load_lab

    solvers = {}
    for folder in lab_folders():
        test_file = folder / "test_lab.py"
        if not test_file.is_file():
            raise RuntimeError(f"{folder.name} has no test_lab.py")
        module = load_test_module(folder)
        if not hasattr(module, "solve"):
            raise RuntimeError(f"{test_file} does not define solve(partial=False)")
        solvers[load_lab(folder).id] = module.solve
    return solvers
