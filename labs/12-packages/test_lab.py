"""Solver and folder tests for the packages lab."""

from __future__ import annotations

import unittest
from pathlib import Path

from linux_practice_labs.util import run
from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    v = cur["variables"]
    answers = work / "answers"

    # Task 1: install lpl-tool
    run(["apt-get", "install", "-y", v["tool_pkg"]])

    # Task 2: dpkg -L and dpkg -S
    (answers / "dpkg-info.txt").write_text(
        f"/usr/local/share/{v['share_subdir']}/tool.txt\n{v['tool_pkg']}\n",
        encoding="utf-8",
    )

    if partial:
        return

    # Task 3: apt-cache policy version
    (answers / "version.txt").write_text(f"{v['tool_ver']}\n", encoding="utf-8")

    # Task 4: hold package
    run(["apt-mark", "hold", v["tool_pkg"]])

    # Task 5: purge retired package
    run(["apt-get", "purge", "-y", v["purge_pkg"]])

    # Task 6: fix config and install broken package + dependency
    Path(f"/etc/{v['etc_subdir']}/service.conf").write_text("READY=yes\n", encoding="utf-8")
    deb = work / "incoming" / f"{v['broken_pkg']}_1.0-1_all.deb"
    run(["dpkg", "-i", str(deb)], check=False)
    run(["apt-get", "install", "-y", "-f"])


class LabFolderTests(unittest.TestCase):
    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_with_scenario_and_variables(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertEqual(lab.id, "packages")
        self.assertTrue(lab.scenario)
        variables = lab.make_variables(__import__("random").Random(1))
        self.assertIsInstance(variables, dict)
        self.assertTrue(variables)

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)


if __name__ == "__main__":
    unittest.main()
