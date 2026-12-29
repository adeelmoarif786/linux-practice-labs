"""Reference solution and tests for the template lab. Not shown to students."""

from __future__ import annotations

import unittest
from pathlib import Path

from tests.support import current


def solve(partial: bool = False) -> None:
    """Do the tasks the way a correct student would.

    With partial=True, complete only some tasks, so the tests can confirm
    that an unfinished lab does not pass.
    """
    cur = current()
    work = Path(cur["workdir"])
    if partial:
        return
    # Complete every task here.
    _ = work


class LabFolderTests(unittest.TestCase):
    """Checks that this lab folder is complete and loads on its own."""

    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")
