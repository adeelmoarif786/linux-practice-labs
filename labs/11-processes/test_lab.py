"""Solver and folder tests for the processes lab."""

from __future__ import annotations

import os
import signal
import subprocess
import time
import unittest
from pathlib import Path

from linux_practice_labs.util import run
from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    v = cur["variables"]
    answers = work / "answers"

    # Task 1: worker PID
    wpid = int(v["worker_pid"])
    (answers / "worker.pid").write_text(f"{wpid}\n", encoding="utf-8")

    # Task 2: /proc/<pid>
    ppid = ""
    for line in Path(f"/proc/{wpid}/status").read_text(encoding="utf-8").splitlines():
        if line.startswith("PPid:"):
            ppid = line.split(":", 1)[1].strip()
            break
    cwd = os.readlink(f"/proc/{wpid}/cwd")
    (answers / "proc-info.txt").write_text(f"PPID={ppid}\nCWD={cwd}\n", encoding="utf-8")

    if partial:
        return

    # Task 3: renice batch process
    run(["renice", "-n", "10", "-p", str(v["batch_pid"])])

    # Task 4: SIGTERM graceful process
    os.kill(int(v["graceful_pid"]), signal.SIGTERM)
    for _ in range(30):
        if not Path(f"/proc/{v['graceful_pid']}").exists() and (work / "state" / "graceful.log").is_file():
            break
        time.sleep(0.1)

    # Task 5: background job with nice 5
    subprocess.Popen(
        ["nice", "-n", "5", str(work / "bin" / "bg-job.sh")],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    for _ in range(30):
        if (work / "state" / "bg-job.pid").is_file():
            break
        time.sleep(0.1)

    # Task 6: SIGKILL runaway + fix daemon.conf + SIGHUP daemon
    os.kill(int(v["runaway_pid"]), signal.SIGKILL)
    (work / "etc" / "daemon.conf").write_text("MODE=active\n", encoding="utf-8")
    os.kill(int(v["daemon_pid"]), signal.SIGHUP)
    for _ in range(30):
        status = work / "state" / "daemon.status"
        if status.is_file() and "RELOADED:active" in status.read_text(encoding="utf-8"):
            break
        time.sleep(0.1)


class LabFolderTests(unittest.TestCase):
    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_with_scenario_and_variables(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertEqual(lab.id, "processes")
        self.assertTrue(lab.scenario)
        variables = lab.make_variables(__import__("random").Random(1))
        self.assertIsInstance(variables, dict)
        self.assertTrue(variables)

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)


if __name__ == "__main__":
    unittest.main()
