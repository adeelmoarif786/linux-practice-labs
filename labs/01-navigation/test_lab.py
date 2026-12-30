from __future__ import annotations

import os
import unittest
from pathlib import Path

from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    v = cur["variables"]
    answers = work / "answers"

    hidden = (work / "site" / v["zone"] / v["hidden_name"]).resolve()
    (answers / "hidden-path.txt").write_text(str(hidden) + "\n", encoding="utf-8")
    if partial:
        return

    (answers / "gzip-file.txt").write_text(v["gzip_name"] + "\n", encoding="utf-8")

    os_id = "linux"
    for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
        if line.startswith("ID="):
            os_id = line.split("=", 1)[1].strip().strip('"').strip("'")
            break
    (answers / "system.txt").write_text(f"{os.uname().release}\n{os_id}\n", encoding="utf-8")

    dirs = ["/etc", "/var", "/proc", "/tmp"]
    layout = [dirs[i] for i in v["quiz_order"]]
    (answers / "layout.txt").write_text("\n".join(layout) + "\n", encoding="utf-8")

    (answers / "docs.txt").write_text("5\n-a\n", encoding="utf-8")

    token = (work / "releases" / v["good_release"] / ".target").read_text(encoding="utf-8").strip()
    (answers / "recovered-token.txt").write_text(token + "\n", encoding="utf-8")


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
