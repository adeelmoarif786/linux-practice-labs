"""Solver and folder tests for the systemd lab."""

from __future__ import annotations

import time
import unittest
from pathlib import Path

from linux_practice_labs.util import run
from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    v = cur["variables"]
    unit_dir = Path("/etc/systemd/system")

    # Task 1 & 2: create, enable, and start worker unit
    worker = v["worker_unit"]
    (unit_dir / worker).write_text(
        "[Unit]\n"
        "Description=Lab worker service\n\n"
        "[Service]\n"
        "Type=simple\n"
        f"ExecStart={work}/bin/worker.sh\n\n"
        "[Install]\n"
        "WantedBy=multi-user.target\n",
        encoding="utf-8",
    )
    run(["systemctl", "daemon-reload"])
    run(["systemctl", "enable", "--now", worker])
    for _ in range(20):
        if (work / "state" / "worker.out").is_file():
            break
        time.sleep(0.1)

    if partial:
        return

    # Task 3: drop-in override
    dropin = unit_dir / f"{worker}.d"
    dropin.mkdir(exist_ok=True)
    (dropin / "override.conf").write_text(
        "[Service]\n"
        "Restart=on-failure\n"
        "RestartSec=2\n"
        f"Environment=LAB_TAG={v['token']}\n",
        encoding="utf-8",
    )
    run(["systemctl", "daemon-reload"])
    run(["systemctl", "restart", worker])

    # Task 4: journalctl -u -p err
    (work / "answers" / "journal-err.txt").write_text(f"{v['err_code']}\n", encoding="utf-8")

    # Task 5: stop and disable noisy service
    run(["systemctl", "disable", "--now", v["noisy_unit"]])

    # Task 6: fix broken service
    broken = v["broken_unit"]
    broken_path = unit_dir / broken
    broken_path.write_text(
        broken_path.read_text(encoding="utf-8").replace("app-missing.sh", "app-real.sh"),
        encoding="utf-8",
    )
    run(["systemctl", "daemon-reload"])
    run(["systemctl", "restart", broken])
    for _ in range(20):
        if (work / "state" / "app.out").is_file():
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
        self.assertEqual(lab.id, "systemd")
        self.assertTrue(lab.scenario)
        variables = lab.make_variables(__import__("random").Random(1))
        self.assertIsInstance(variables, dict)
        self.assertTrue(variables)

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)


if __name__ == "__main__":
    unittest.main()
