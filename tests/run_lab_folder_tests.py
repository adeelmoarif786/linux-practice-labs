"""Run the tests in each lab folder's test_lab.py.

Lab folders start with a number, so they are not importable packages and
unittest discovery cannot load them directly.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from linux_practice_labs.labs import lab_folders  # noqa: E402
from tests.support import load_test_module  # noqa: E402


def main() -> int:
    failed = False
    folders = lab_folders()
    template = ROOT / "labs" / "_template"
    if (template / "test_lab.py").is_file():
        folders.append(template)
    for folder in folders:
        print(f"== {folder.name}")
        try:
            module = load_test_module(folder)
        except Exception as exc:
            print(f"FAIL: could not load {folder / 'test_lab.py'}: {exc}")
            failed = True
            continue
        suite = unittest.defaultTestLoader.loadTestsFromModule(module)
        result = unittest.TextTestRunner(verbosity=1).run(suite)
        if not result.wasSuccessful():
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
