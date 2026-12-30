from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    v = cur["variables"]
    mark = v["token"]
    answers = work / "answers"

    proc = subprocess.run([str(work / "bin" / "collector.sh")], capture_output=True, text=True, check=True)
    (answers / "out.txt").write_text(proc.stdout, encoding="utf-8")
    (answers / "err.txt").write_text(proc.stderr, encoding="utf-8")
    if partial:
        return

    b1 = (work / "data" / "batch1.txt").read_text(encoding="utf-8")
    b2 = (work / "data" / "batch2.txt").read_text(encoding="utf-8")
    (answers / "all-items.txt").write_text(b1 + b2, encoding="utf-8")
    uniq = sorted(set((b1 + b2).splitlines()))
    (answers / "unique-items.txt").write_text("\n".join(uniq) + "\n", encoding="utf-8")

    pat = re.compile(rf"^(WARN|ERR) {re.escape(v['prefix'])}-[0-9]{{3}}\b")
    alerts = [
        line
        for line in (work / "logs" / "auth.log").read_text(encoding="utf-8").splitlines()
        if pat.search(line)
    ]
    (answers / "alerts.txt").write_text("\n".join(alerts) + "\n", encoding="utf-8")

    depts = sorted({
        line.split(":")[1].upper()
        for line in (work / "data" / "users.csv").read_text(encoding="utf-8").splitlines()
        if line.strip()
    })
    (answers / "departments.txt").write_text("\n".join(depts) + "\n", encoding="utf-8")

    slow = sorted(
        f"{parts[2]} {parts[4]}"
        for line in (work / "logs" / "requests.log").read_text(encoding="utf-8").splitlines()
        if (parts := line.split()) and parts[3] == "500"
    )
    (answers / "slow-500.txt").write_text("\n".join(slow) + "\n", encoding="utf-8")

    conf_path = work / "config" / "service.conf"
    conf = conf_path.read_text(encoding="utf-8")
    conf = conf.replace(f"old-{mark}.internal", f"new-{mark}.internal").replace("#timeout=30", "timeout=30")
    conf_path.write_text(conf, encoding="utf-8")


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
