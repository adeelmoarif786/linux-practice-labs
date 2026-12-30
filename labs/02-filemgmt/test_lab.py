from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    v = cur["variables"]
    rel = work / "release" / v["ver"]

    for sub in ("bin", "config", "logs"):
        (rel / sub).mkdir(parents=True, exist_ok=True)
    (rel / "config" / ".keep").touch()
    if partial:
        return

    shutil.copytree(work / "templates" / v["tpl_name"], rel / v["tpl_name"])

    for i in (1, 2, 3):
        shutil.move(str(work / "staging" / f"app-{i}.conf"), str(rel / "config" / f"app-{i}.conf"))
    shutil.move(str(work / "staging" / v["draft_name"]), str(rel / "README.txt"))

    for tmp in (work / "cleanup").glob("*.tmp"):
        tmp.unlink()
    (work / "cleanup" / v["obsolete_dir"]).rmdir()

    shutil.move(str(work / "tricky" / v["space_file"]), str(rel / "quarterly-report.txt"))
    (work / "tricky" / v["dash_file"]).unlink()


class LabFolderTests(unittest.TestCase):
    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_with_scenario_and_variables(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertTrue(lab.id)
        self.assertTrue(lab.scenario)
        variables = lab.make_variables(__import__("random").Random(1))
        self.assertIsInstance(variables, dict)
        self.assertTrue(variables)

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)
