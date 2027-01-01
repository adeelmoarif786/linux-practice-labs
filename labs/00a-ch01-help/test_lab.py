from __future__ import annotations

import subprocess
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    answers = Path(cur["workdir"]) / "answers"

    year = str(datetime.now(timezone.utc).year)
    (answers / "utc-year.txt").write_text(year + "\n", encoding="utf-8")
    if partial:
        return

    (answers / "section.txt").write_text("5\n", encoding="utf-8")

    apropos_out = subprocess.run(
        ["apropos", "passwd"], text=True, capture_output=True, check=False
    )
    if apropos_out.returncode == 0 and "passwd (1)" in apropos_out.stdout and "passwd (5)" in apropos_out.stdout:
        (answers / "apropos-passwd.txt").write_text(apropos_out.stdout, encoding="utf-8")
    else:
        # Fallback if mandb cache is missing on a minimal CI image
        subprocess.run(["mandb", "-q"], check=False)
        apropos_out = subprocess.run(
            ["apropos", "passwd"], text=True, capture_output=True, check=False
        )
        (answers / "apropos-passwd.txt").write_text(apropos_out.stdout, encoding="utf-8")

    doc_entries = sorted(p.name for p in Path("/usr/share/doc/bash").iterdir())
    (answers / "bash-doc.txt").write_text("\n".join(doc_entries) + "\n", encoding="utf-8")


class LabFolderTests(unittest.TestCase):
    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_as_guided(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertEqual(lab.id, "ch01-help")
        self.assertEqual(lab.kind, "guided")
        self.assertEqual(lab.requires_servers, [])
        self.assertTrue(lab.scenario)
        variables = lab.make_variables(__import__("random").Random(1))
        self.assertIsInstance(variables, dict)
        self.assertTrue(variables)

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)
