from __future__ import annotations
import unittest

from pathlib import Path

from tests.support import current
from linux_practice_labs.util import run


def solve(partial: bool = False) -> None:
    cur = current()
    variables = cur["variables"]
    group = variables["group"]
    operator = variables["operator"]
    service = variables["service"]
    helper = variables["helper"]
    departed = variables["departed"]
    run(["groupadd", group])
    if partial:
        return
    run(
        [
            "useradd",
            "--create-home",
            "--shell",
            "/bin/bash",
            "--comment",
            "Lab operator",
            operator,
        ]
    )
    run(["usermod", "-aG", group, operator])
    run(["passwd", "-l", departed])
    run(
        [
            "useradd",
            "--no-create-home",
            "--shell",
            "/usr/sbin/nologin",
            service,
        ]
    )
    run(["usermod", "--shell", "/bin/bash", helper])
    run(["usermod", "-aG", group, helper])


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
