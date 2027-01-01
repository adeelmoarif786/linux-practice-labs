from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from tests.support import current


def solve(partial: bool = False) -> None:
    work = Path(current()["workdir"])
    practice = work / "practice"
    (practice / "docs").mkdir(parents=True, exist_ok=True)
    (practice / "notes").mkdir(parents=True, exist_ok=True)
    (practice / "docs" / ".keep").touch()
    if partial:
        return
    shutil.copyfile(work / "source" / "welcome.txt", practice / "docs" / "welcome.txt")
    shutil.copytree(work / "templates" / "kit", practice / "kit")
    for name in ("note-1.txt", "note-2.txt"):
        shutil.move(str(work / "staging" / name), str(practice / "notes" / name))
    shutil.move(str(practice / "docs" / "welcome.txt"), str(practice / "docs" / "hello.txt"))
    (work / "trash" / "old.tmp").unlink()
    (work / "trash" / "obsolete").rmdir()


class LabFolderTests(unittest.TestCase):
    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_as_guided(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertEqual(lab.id, "ch02-files")
        self.assertEqual(lab.kind, "guided")
        self.assertEqual(lab.requires_servers, [])

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)
