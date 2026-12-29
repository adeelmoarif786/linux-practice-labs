from __future__ import annotations
import unittest

import os
from pathlib import Path

from tests.support import current
from linux_practice_labs.util import run


def solve(partial: bool = False) -> None:
    cur = current()
    variables = cur["variables"]
    user = variables["user"]
    status = variables["status_cmd"]
    restart = variables["restart_cmd"]
    sudoers = Path(variables["sudoers"])
    draft = Path(cur["workdir"]) / "draft-sudoers"
    if partial:
        # Complete only the first task: allow the status command, nothing else.
        content = f"{user} ALL=(root) {status}\n"
        sudoers.write_text(content, encoding="utf-8")
        os.chmod(sudoers, 0o440)
        os.chown(sudoers, 0, 0)
        return
    content = (
        f"{user} ALL=(root) {status}\n"
        f"{user} ALL=(root) NOPASSWD: {restart}\n"
    )
    draft.write_text(content, encoding="utf-8")
    checked = run(["visudo", "-cf", str(draft)], check=False)
    if checked.returncode != 0:
        raise RuntimeError(checked.stderr)
    sudoers.write_text(content, encoding="utf-8")
    os.chmod(sudoers, 0o440)
    os.chown(sudoers, 0, 0)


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

    def test_password_rule_is_checked_per_command(self) -> None:
        from linux_practice_labs.labs import load_lab

        check = __import__("sys").modules[type(load_lab(self.folder)).__module__]._allows_without_password
        head = "User u may run the following commands on host:\n"
        self.assertTrue(check(head + "    (root) /a\n    (root) NOPASSWD: /b\n", "/b"))
        self.assertFalse(check(head + "    (root) NOPASSWD: /a\n    (root) /b\n", "/b"))
        self.assertTrue(check(head + "    (root) NOPASSWD: /a,\n        /b\n", "/b"))
        self.assertFalse(check(head + "    (root) NOPASSWD: /a, PASSWD: /b\n", "/b"))
