from __future__ import annotations

import os
import shutil
import unittest
from pathlib import Path

from tests.support import current


def solve(partial: bool = False) -> None:
    work = Path(current()["workdir"])
    os.link(work / "originals" / "report.txt", work / "links" / "report-hard.txt")
    if partial:
        return
    os.symlink("../originals/report.txt", work / "links" / "report-soft.txt")
    (work / "app" / "settings.ini").unlink()
    shutil.copyfile(work / "app" / "settings.ini.good", work / "app" / "settings.ini")


class LabFolderTests(unittest.TestCase):
    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_as_guided(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertEqual(lab.id, "ch02-links")
        self.assertEqual(lab.kind, "guided")
        self.assertEqual(lab.requires_servers, [])

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)
