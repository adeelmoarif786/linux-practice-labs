from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    v = cur["variables"]
    lab_home = work / "home"
    answers = work / "answers"

    bashrc = lab_home / ".bashrc"
    text = bashrc.read_text(encoding="utf-8")
    text += f"\nexport APP_ENV={v['app_env']}\n"
    bashrc.write_text(text, encoding="utf-8")
    if partial:
        return

    # Fix broken PATH and add alias in .bashrc
    fixed_lines = [
        line for line in bashrc.read_text(encoding="utf-8").splitlines()
        if "/nonexistent/only" not in line
    ]
    fixed_lines.append("alias llab='ls -la'")
    bashrc.write_text("\n".join(fixed_lines) + "\n", encoding="utf-8")

    # Add lab_home/bin to PATH in .profile
    profile = lab_home / ".profile"
    profile.write_text(
        profile.read_text(encoding="utf-8") + '\nexport PATH="$HOME/bin:$PATH"\n',
        encoding="utf-8",
    )

    ls_path = shutil.which("ls") or "/usr/bin/ls"
    (answers / "commands.txt").write_text(f"{ls_path}\nbuiltin\n", encoding="utf-8")

    proc = subprocess.run(
        [str(work / "bin" / "check-env.sh")],
        env={"LAB_CODE": v["export_code"], "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        check=True,
    )
    (answers / "exported.txt").write_text(proc.stdout, encoding="utf-8")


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
