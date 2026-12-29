"""Discover labs from the labs/ folders, in folder-name order.

Each lab lives in its own folder, such as labs/01-files/, with a lab.py that
defines one Lab subclass. Folders whose names start with "_" or "." (such as
labs/_template) are not labs. Adding a folder adds a lab.
"""

from __future__ import annotations

import importlib.util
import inspect
import os
import sys
from pathlib import Path

from linux_practice_labs.labs.base import Lab


class LabDiscoveryError(RuntimeError):
    """A lab folder could not be loaded."""


def labs_dir() -> Path:
    """Return the labs/ directory, next to the installed or checked-out package."""
    override = os.environ.get("LINUX_PRACTICE_LABS_DIR")
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[2] / "labs"


def lab_folders(root: Path | None = None) -> list[Path]:
    root = root or labs_dir()
    if not root.is_dir():
        return []
    return sorted(
        path
        for path in root.iterdir()
        if path.is_dir()
        and not path.name.startswith(("_", "."))
        and (path / "lab.py").is_file()
    )


def load_lab(folder: Path) -> Lab:
    module_name = "linux_practice_labs_lab_" + "".join(
        ch if ch.isalnum() else "_" for ch in folder.name
    )
    spec = importlib.util.spec_from_file_location(module_name, folder / "lab.py")
    if spec is None or spec.loader is None:
        raise LabDiscoveryError(f"Could not load {folder / 'lab.py'}.")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        sys.modules.pop(module_name, None)
        raise LabDiscoveryError(f"Could not load {folder / 'lab.py'}: {exc}") from exc

    classes = [
        obj
        for _, obj in inspect.getmembers(module, inspect.isclass)
        if issubclass(obj, Lab) and obj is not Lab and obj.__module__ == module_name
    ]
    if len(classes) != 1:
        raise LabDiscoveryError(
            f"{folder / 'lab.py'} must define exactly one Lab subclass, found {len(classes)}."
        )
    lab = classes[0]()
    if not lab.id:
        raise LabDiscoveryError(f"{folder / 'lab.py'} does not set a lab id.")
    lab.folder = folder
    return lab


def discover_labs(root: Path | None = None) -> list[Lab]:
    labs: list[Lab] = []
    seen: dict[str, Path] = {}
    for folder in lab_folders(root):
        lab = load_lab(folder)
        if lab.id in seen:
            raise LabDiscoveryError(
                f"Lab id '{lab.id}' is defined in both {seen[lab.id]} and {folder}."
            )
        seen[lab.id] = folder
        labs.append(lab)
    return labs


LABS: list[Lab] = discover_labs()


def get_lab(lab_id: str) -> Lab | None:
    for lab in LABS:
        if lab.id == lab_id:
            return lab
    return None


def lab_ids() -> list[str]:
    return [lab.id for lab in LABS]
