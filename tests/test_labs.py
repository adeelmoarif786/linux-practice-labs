"""End-to-end lab tests. These must run as root on Ubuntu."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from linux_practice_labs import engine, state
from linux_practice_labs.labs import lab_ids
from linux_practice_labs.util import run, user_exists, group_exists, loop_devices_for
from tests.support import load_solvers

SOLVERS = load_solvers()


def _leftovers(before_users, before_groups, before_loops, before_vgs, before_netns, before_sudoers, before_archives=None) -> list[str]:
    problems = []
    users = {entry.pw_name for entry in __import__("pwd").getpwall()}
    groups = {entry.gr_name for entry in __import__("grp").getgrall()}
    for name in sorted(users - before_users):
        if name.startswith("lpl"):
            problems.append(f"user left behind: {name}")
    for name in sorted(groups - before_groups):
        if name.startswith("lpl"):
            problems.append(f"group left behind: {name}")
    loops = set(run(["losetup", "-a"], check=False).stdout.splitlines())
    for line in sorted(loops - before_loops):
        problems.append(f"loop device left behind: {line}")
    vgs = set(run(["vgs", "--noheadings", "-o", "vg_name"], check=False).stdout.split())
    for name in sorted(vgs - before_vgs):
        if name.startswith("lpl"):
            problems.append(f"volume group left behind: {name}")
    netns = set(run(["ip", "netns", "list"], check=False).stdout.split())
    for name in sorted(netns - before_netns):
        if name.startswith("lpl"):
            problems.append(f"namespace left behind: {name}")
    sudoers = set(Path("/etc/sudoers.d").glob("lpl-*"))
    for path in sorted(sudoers - before_sudoers):
        problems.append(f"sudoers file left behind: {path}")
    for path in sorted(set(Path("/etc/lvm/archive").glob("lplvg*")) - set(before_archives or ())):
        problems.append(f"LVM archive left behind: {path}")
    work_root = Path("/var/tmp/linux-practice-labs")
    if work_root.exists():
        leftovers = list(work_root.glob("*"))
        if leftovers:
            problems.append("temp files left behind: " + ", ".join(str(path) for path in leftovers))
    mounts = Path("/proc/self/mountinfo").read_text(encoding="utf-8")
    if "/var/tmp/linux-practice-labs/" in mounts:
        problems.append("lab mount left behind")
    for path in Path("/etc/systemd/system").glob("lpl-*"):
        problems.append(f"systemd unit left behind: {path}")
    for path in Path("/var/lib/systemd/timers").glob("stamp-lpl-*"):
        problems.append(f"systemd timer timestamp left behind: {path}")
    for path in Path("/home").glob("lplcron-*"):
        problems.append(f"lab user home still present: {path}")
    for path in Path("/etc/cron.d").glob("lpl-*"):
        problems.append(f"cron.d file left behind: {path}")
    for path in Path("/etc/apt/sources.list.d").glob("lpl-*"):
        problems.append(f"apt source left behind: {path}")
    pkgs = run(["dpkg-query", "-W", "-f=${Package}\n", "lpl-*"], check=False).stdout.split()
    for pkg in pkgs:
        if pkg.startswith("lpl-"):
            problems.append(f"lab package left behind: {pkg}")
    holds = run(["apt-mark", "showhold"], check=False).stdout.split()
    for pkg in holds:
        if pkg.startswith("lpl-"):
            problems.append(f"lab package hold left behind: {pkg}")
    return problems


@unittest.skipUnless(os.geteuid() == 0, "lab integration tests need root")
class LabLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="lpl-state-")
        os.environ["LINUX_PRACTICE_LABS_STATE"] = self.temp.name
        self.before_users = {entry.pw_name for entry in __import__("pwd").getpwall()}
        self.before_groups = {entry.gr_name for entry in __import__("grp").getgrall()}
        self.before_loops = set(run(["losetup", "-a"], check=False).stdout.splitlines())
        self.before_vgs = set(run(["vgs", "--noheadings", "-o", "vg_name"], check=False).stdout.split())
        self.before_netns = set(run(["ip", "netns", "list"], check=False).stdout.split())
        self.before_sudoers = set(Path("/etc/sudoers.d").glob("lpl-*"))
        self.before_archives = set(Path("/etc/lvm/archive").glob("lplvg*"))

    def tearDown(self) -> None:
        current = state.load_current()
        if current:
            try:
                engine.abandon_lab()
            except Exception:
                pass
        self.temp.cleanup()
        os.environ.pop("LINUX_PRACTICE_LABS_STATE", None)

    def test_every_lab_lifecycle(self) -> None:
        for lab_id in lab_ids():
            with self.subTest(lab=lab_id):
                self._exercise_lab(lab_id)

    def _exercise_lab(self, lab_id: str) -> None:
        try:
            self._exercise_lab_body(lab_id)
        finally:
            if state.load_current():
                engine.abandon_lab()

    def _exercise_lab_body(self, lab_id: str) -> None:
        start = engine.start_lab(lab_id)
        self.assertIn("Tasks", start)
        self.assertIn("Workspace:", start)

        check = engine.check_progress()
        self.assertIn("not yet", check)
        from linux_practice_labs.labs import get_lab
        tasks = get_lab(lab_id).tasks(engine._context_from_current(state.load_current()))
        self.assertTrue(tasks)
        self.assertEqual(
            [line for line in check.splitlines() if line.startswith("Task ")],
            [f"Task {task.number}: not yet  {task.title}" for task in tasks],
        )
        untouched = engine.finish_lab()
        self.assertIn("Lab result: not passed", untouched)
        self.assertIn("FAIL", untouched)
        self._assert_clean()

        engine.start_lab(lab_id)
        SOLVERS[lab_id](partial=True)
        partial_check = engine.check_progress()
        self.assertIn("done", partial_check)
        self.assertIn("not yet", partial_check)
        partial_report = engine.finish_lab()
        self.assertIn("Lab result: not passed", partial_report)
        self.assertIn("Weaknesses and what to practise next:", partial_report)
        self.assertIn("Task ", partial_report)
        self.assertNotIn("Weaknesses and what to practise next:\n  none", partial_report)
        self._assert_clean()

        engine.start_lab(lab_id)
        SOLVERS[lab_id](partial=False)
        full_report = engine.finish_lab()
        self.assertIn("Lab result: passed", full_report)
        self.assertIn("Score: 100/100", full_report)
        self._assert_clean()

    def _assert_clean(self) -> None:
        problems = _leftovers(
            self.before_users,
            self.before_groups,
            self.before_loops,
            self.before_vgs,
            self.before_netns,
            self.before_sudoers,
            self.before_archives,
        )
        self.assertEqual(problems, [])


@unittest.skipUnless(os.geteuid() == 0, "lab integration tests need root")
class RecoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="lpl-recover-")
        os.environ["LINUX_PRACTICE_LABS_STATE"] = self.temp.name

    def tearDown(self) -> None:
        current = state.load_current()
        if current:
            try:
                engine.abandon_lab()
            except Exception:
                pass
        self.temp.cleanup()
        os.environ.pop("LINUX_PRACTICE_LABS_STATE", None)

    def test_interrupted_start_is_cleaned(self) -> None:
        engine.start_lab("files")
        current = state.load_current()
        current["status"] = "starting"
        state.save_current(current)
        note = engine.recover_interrupted()
        self.assertIsNotNone(note)
        self.assertIsNone(state.load_current())
        work_root = Path("/var/tmp/linux-practice-labs")
        if work_root.exists():
            self.assertEqual(list(work_root.glob("files-*")), [])

    def test_rerun_after_finish(self) -> None:
        engine.start_lab("files")
        SOLVERS["files"](partial=False)
        engine.finish_lab()
        engine.start_lab("files")
        engine.abandon_lab()


if __name__ == "__main__":
    unittest.main()
