"""Solver and folder tests for the scheduling lab."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from linux_practice_labs.util import run
from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    v = cur["variables"]
    cron_user = v["cron_user"]
    cron_d = Path("/etc/cron.d")
    unit_dir = Path("/etc/systemd/system")

    # Task 1: user crontab
    run(
        ["crontab", "-u", cron_user, "-"],
        input_text=f"*/15 * * * * {work}/bin/heartbeat.sh\n",
    )

    # Task 2: /etc/cron.d backup drop-in
    backup_path = cron_d / v["backup_cron"]
    backup_path.write_text(f"30 2 * * * {cron_user} {work}/bin/snapshot.sh\n", encoding="utf-8")
    os.chmod(backup_path, 0o644)

    if partial:
        return

    # Task 3: at job (or fallback timer)
    if v["has_at"]:
        run(
            ["at", "now + 1 hour"],
            input_text=f"echo {v['at_marker']} > {work}/state/at-job.txt\n",
        )
    else:
        (unit_dir / v["once_svc"]).write_text(
            "[Unit]\nDescription=One-time lab job\n\n"
            "[Service]\nType=oneshot\n"
            f"ExecStart=/bin/sh -c 'echo {v['at_marker']} > {work}/state/at-job.txt'\n",
            encoding="utf-8",
        )
        (unit_dir / v["once_timer"]).write_text(
            "[Unit]\nDescription=One-time lab timer\n\n"
            "[Timer]\nOnActiveSec=1h\n",
            encoding="utf-8",
        )
        run(["systemctl", "daemon-reload"])
        run(["systemctl", "start", v["once_timer"]])

    # Task 4: systemd timer + service
    (unit_dir / v["report_svc"]).write_text(
        "[Unit]\n"
        "Description=Lab report service\n\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"ExecStart={work}/bin/report.sh\n",
        encoding="utf-8",
    )
    (unit_dir / v["report_timer"]).write_text(
        "[Unit]\n"
        "Description=Lab hourly report timer\n\n"
        "[Timer]\n"
        "OnCalendar=hourly\n"
        "Persistent=true\n\n"
        "[Install]\n"
        "WantedBy=timers.target\n",
        encoding="utf-8",
    )
    run(["systemctl", "daemon-reload"])
    run(["systemctl", "enable", "--now", v["report_timer"]])

    # Task 5: run now
    run(["systemctl", "start", v["report_svc"]])

    # Task 6: fix broken cron job
    broken_path = cron_d / v["broken_cron"]
    broken_path.write_text(
        f"PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:{work}/custom-bin\n"
        f"*/10 * * * * {cron_user} {work}/bin/broken-job.sh\n",
        encoding="utf-8",
    )
    os.chmod(broken_path, 0o644)
    os.chmod(work / "bin" / "broken-job.sh", 0o755)


class LabFolderTests(unittest.TestCase):
    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_with_scenario_and_variables(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertEqual(lab.id, "scheduling")
        self.assertTrue(lab.scenario)
        variables = lab.make_variables(__import__("random").Random(1))
        self.assertIsInstance(variables, dict)
        self.assertTrue(variables)

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)


if __name__ == "__main__":
    unittest.main()
