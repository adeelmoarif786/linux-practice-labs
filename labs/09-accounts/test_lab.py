"""Solver and folder tests for the accounts lab."""

from __future__ import annotations

import os
import subprocess
import unittest
from pathlib import Path

from linux_practice_labs.util import run
from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    v = cur["variables"]

    # Task 1: password and aging
    run(["chpasswd"], input_text=f"{v['acct_user']}:LabPass-{v['token']}!\n")
    run(["chage", "-m", "7", "-M", "90", "-W", "14", v["acct_user"]])

    # Task 2: su - login shell
    handoff = work / "handoff"
    run(
        [
            "su",
            "-",
            v["acct_user"],
            "-c",
            f"id -un > {handoff}/whoami.txt && pwd > {handoff}/home.txt",
        ]
    )

    if partial:
        return

    # Task 3: delete retired user and group
    run(["userdel", "-r", v["retired_user"]])
    run(["groupdel", v["retired_group"]])

    # Task 4: umask 0027
    snippet = work / "profile" / "shared-umask.sh"
    snippet.write_text("umask 0027\n", encoding="utf-8")
    subprocess.run(
        [
            "bash",
            "-c",
            f"source {str(snippet)!r} && touch {str(work / 'shared' / v['shared_file'])!r} && mkdir -p {str(work / 'shared' / v['shared_dir'])!r}",
        ],
        check=True,
    )

    # Task 5: SUID audit
    expected = sorted([v["suid_a"], v["suid_b"]])
    (work / "answers" / "suid-files.txt").write_text("\n".join(expected) + "\n", encoding="utf-8")

    # Task 6: un-expire and unlock
    run(["chage", "-E", "-1", v["expired_user"]])
    run(["passwd", "-u", v["expired_user"]])


class LabFolderTests(unittest.TestCase):
    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_with_scenario_and_variables(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertEqual(lab.id, "accounts")
        self.assertTrue(lab.scenario)
        variables = lab.make_variables(__import__("random").Random(1))
        self.assertIsInstance(variables, dict)
        self.assertTrue(variables)

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)


if __name__ == "__main__":
    unittest.main()
