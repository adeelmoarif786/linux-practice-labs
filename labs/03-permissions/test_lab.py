from __future__ import annotations
import unittest

from pathlib import Path

from tests.support import current
from linux_practice_labs.util import run


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    variables = cur["variables"]
    report = work / "docs" / "report.txt"
    run(["chown", f"{variables['writer']}:{variables['group']}", str(report)])
    run(["chmod", "640", str(report)])
    if partial:
        return
    run(["chgrp", variables["group"], str(work / "shared")])
    run(["chmod", "770", str(work / "shared")])
    run(["chgrp", variables["group"], str(work / "teamdrop")])
    run(["chmod", "2770", str(work / "teamdrop")])
    run(["chmod", "1777", str(work / "scratch")])
    run(["setfacl", "-m", f"u:{variables['reader']}:r", str(work / "secret" / "plan.txt")])
    run(["chmod", "700", str(work / "vault")])


class LabFolderTests(unittest.TestCase):
    """Checks that this lab folder is complete and loads on its own."""

    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_with_scenario_and_variables(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertTrue(lab.id)
        self.assertTrue(lab.scenario, "the lab should describe its scenario")
        variables = lab.make_variables(__import__("random").Random(1))
        self.assertIsInstance(variables, dict)
        self.assertTrue(variables, "make_variables should return the values for this run")

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)
