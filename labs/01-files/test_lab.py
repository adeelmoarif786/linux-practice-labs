from __future__ import annotations
import unittest

import os
import tarfile
from pathlib import Path

from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    variables = cur["variables"]
    ledger = next((work / "inbox").rglob(variables["ledger_name"]))
    answers = work / "answers"
    answers.mkdir(exist_ok=True)
    (answers / "ledger.csv").write_text(ledger.read_text(encoding="utf-8"), encoding="utf-8")
    if partial:
        return

    size_kib = int(variables["size_kib"])
    lines = []
    for path in (work / "varlog").rglob("*.log"):
        if path.stat().st_size > size_kib * 1024:
            lines.append(str(path.relative_to(work / "varlog")))
    (answers / "large-logs.txt").write_text("\n".join(sorted(lines)) + "\n", encoding="utf-8")

    os.link(answers / "ledger.csv", answers / "hardlink-ledger.csv")
    os.symlink("ledger.csv", answers / "ledger-link")

    matches = []
    needle = variables["error_token"]
    for path in (work / "logs").rglob("*"):
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                if needle in line:
                    matches.append(line)
    (answers / "errors.txt").write_text("\n".join(matches) + "\n", encoding="utf-8")

    with tarfile.open(answers / "backup.tar.gz", "w:gz") as tar:
        tar.add(work / "project", arcname="project")

    good = (work / "app" / "config.ini.good").read_text(encoding="utf-8")
    config = work / "app" / "config.ini"
    config.unlink()
    config.write_text(good, encoding="utf-8")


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
