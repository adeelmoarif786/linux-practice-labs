"""Regression checks for initial state, reboot recovery, and cleanup."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
import uuid
from pathlib import Path

from linux_practice_labs import engine, state
from linux_practice_labs.util import loop_devices_for, run
from tests.support import load_solvers


@unittest.skipUnless(os.geteuid() == 0, "lab integration tests need root")
class RegressionTests(unittest.TestCase):
    def setUp(self):
        self.previous = os.environ.get("LINUX_PRACTICE_LABS_STATE")
        self.temp = tempfile.TemporaryDirectory(prefix="lpl-regression-")
        os.environ["LINUX_PRACTICE_LABS_STATE"] = self.temp.name
        self.sentinels = []

    def tearDown(self):
        try:
            if state.load_current():
                engine.abandon_lab()
        finally:
            for path in self.sentinels:
                path.unlink(missing_ok=True)
            self.temp.cleanup()
            if self.previous is None:
                os.environ.pop("LINUX_PRACTICE_LABS_STATE", None)
            else:
                os.environ["LINUX_PRACTICE_LABS_STATE"] = self.previous

    def test_departed_account_starts_unlocked(self):
        briefing = engine.start_lab("users")
        current = state.load_current()
        departed = current["variables"]["departed"]
        initial = run(["getent", "shadow", departed]).stdout.strip().split(":")[1]
        self.assertTrue(initial.startswith("$"), "departed account needs a password hash")
        self.assertEqual(run(["passwd", "-S", departed]).stdout.split()[1], "P")
        self.assertFalse(initial in briefing, "password hash appeared in the briefing")
        self.assertFalse(initial in json.dumps(current), "password hash appeared in lab state")

        run(["passwd", "-l", departed])
        report = engine.finish_lab()
        self.assertRegex(report, r"Task 4: PASS")
        self.assertIn("Lab result: not passed", report)

    def _simulate_reboot(self, detach=True):
        current = state.load_current()
        image = current["variables"]["image"]
        if detach:
            for device in loop_devices_for(image):
                run(["losetup", "-d", device])
        current = state.load_current()
        current["variables"]["storage_boot_id"] = "previous-boot"
        state.save_current(current)

    def test_storage_attaches_only_after_student_action(self):
        engine.start_lab("storage")
        image = state.load_current()["variables"]["image"]
        self.assertEqual(loop_devices_for(image), [])
        engine.show_tasks()
        engine.check_progress()
        self.assertEqual(loop_devices_for(image), [])
        self._simulate_reboot()
        engine.reset_lab()

        image = state.load_current()["variables"]["image"]
        self._simulate_reboot()
        engine.check_progress()
        self.assertEqual(loop_devices_for(image), [], "reboot must not attach an untouched disk")

        run(["losetup", "--find", "--show", "-P", image])
        engine.check_progress()
        self._simulate_reboot()
        engine.check_progress()
        self.assertEqual(len(loop_devices_for(image)), 1, "previously attached disk should return after reboot")

    def test_storage_removes_only_its_lvm_metadata(self):
        archive = Path("/etc/lvm/archive")
        backup = Path("/etc/lvm/backup")
        archive.mkdir(parents=True, exist_ok=True)
        backup.mkdir(parents=True, exist_ok=True)
        for action in ("finish", "abandon"):
            with self.subTest(action=action):
                engine.start_lab("storage")
                vg = state.load_current()["variables"]["vg"]
                load_solvers()["storage"](partial=False)
                own = list(archive.glob(f"{vg}_*.vg"))
                self.assertTrue(own, "LVM should have created archive files for this lab")

                other = "lpl-test-" + uuid.uuid4().hex[:8]
                paths = [
                    archive / f"{other}_00000-1.vg",
                    archive / f"{vg}x_00000-1.vg",
                    archive / f"{vg}_keep.txt",
                    backup / other,
                ]
                for path in paths:
                    path.write_text("unrelated test file\n", encoding="utf-8")
                    self.sentinels.append(path)

                if action == "finish":
                    self.assertIn("Score: 100/100", engine.finish_lab())
                else:
                    engine.abandon_lab()

                self.assertEqual(list(archive.glob(f"{vg}_[0-9]*.vg")), [])
                self.assertFalse((backup / vg).exists())
                for path in paths:
                    self.assertTrue(path.exists(), f"unrelated file removed: {path}")
                    path.unlink()


    def test_environment_leaves_real_dotfiles_byte_identical(self):
        import hashlib
        import pwd

        student = os.environ.get("SUDO_USER") or pwd.getpwuid(os.getuid()).pw_name
        home = Path(pwd.getpwnam(student).pw_dir)
        targets = [home / ".bashrc", home / ".profile"]

        def snapshot() -> dict[Path, bytes | None]:
            return {
                p: (hashlib.sha256(p.read_bytes()).digest() if p.is_file() else None)
                for p in targets
            }

        before = snapshot()
        for action in ("finish", "abandon"):
            with self.subTest(action=action):
                engine.start_lab("environment")
                load_solvers()["environment"](partial=False)
                if action == "finish":
                    report = engine.finish_lab()
                    self.assertIn("Score: 100/100", report)
                else:
                    engine.abandon_lab()
                self.assertEqual(snapshot(), before, "real dotfiles changed during environment lab")

    def test_viewing_stops_background_writer_on_cleanup(self):
        import time

        for action in ("finish", "abandon"):
            with self.subTest(action=action):
                engine.start_lab("viewing")
                pid = state.load_current()["variables"].get("writer_pid")
                self.assertIsInstance(pid, int)
                os.kill(pid, 0)
                if action == "finish":
                    load_solvers()["viewing"](partial=False)
                    self.assertIn("Score: 100/100", engine.finish_lab())
                else:
                    engine.abandon_lab()
                time.sleep(0.2)
                with self.assertRaises(OSError):
                    os.kill(pid, 0)


    def test_processes_kills_all_lab_processes_on_cleanup(self):
        import time

        for action in ("finish", "abandon"):
            with self.subTest(action=action):
                engine.start_lab("processes")
                v = state.load_current()["variables"]
                pids = [v["worker_pid"], v["batch_pid"], v["daemon_pid"]]
                if action == "finish":
                    load_solvers()["processes"](partial=False)
                    self.assertIn("Score: 100/100", engine.finish_lab())
                else:
                    engine.abandon_lab()
                time.sleep(0.3)
                for pid in pids:
                    self.assertFalse(Path(f"/proc/{pid}").exists(), f"PID {pid} still alive after {action}")

    def test_packages_restores_dpkg_and_holds_on_cleanup(self):
        before_dpkg = run(["dpkg-query", "-W", "-f=${Package}:${Status}\n"]).stdout
        before_holds = run(["apt-mark", "showhold"]).stdout
        for action in ("finish", "abandon"):
            with self.subTest(action=action):
                engine.start_lab("packages")
                if action == "finish":
                    load_solvers()["packages"](partial=False)
                    self.assertIn("Score: 100/100", engine.finish_lab())
                else:
                    load_solvers()["packages"](partial=True)
                    engine.abandon_lab()
                self.assertEqual(run(["dpkg-query", "-W", "-f=${Package}:${Status}\n"]).stdout, before_dpkg)
                self.assertEqual(run(["apt-mark", "showhold"]).stdout, before_holds)
                self.assertEqual(list(Path("/etc/apt/sources.list.d").glob("lpl-*")), [])


    def test_scheduling_removes_persistent_timer_stamp(self):
        for action in ("finish", "abandon"):
            with self.subTest(action=action):
                engine.start_lab("scheduling")
                timer = state.load_current()["variables"]["report_timer"]
                load_solvers()["scheduling"](partial=False)
                stamp = Path("/var/lib/systemd/timers") / f"stamp-{timer}"
                if action == "finish":
                    self.assertIn("Score: 100/100", engine.finish_lab())
                else:
                    engine.abandon_lab()
                self.assertFalse(stamp.exists(), f"{stamp} left after {action}")


    def test_scheduling_removes_home_while_cron_user_is_running(self):
        import subprocess
        import time

        engine.start_lab("scheduling")
        user = state.load_current()["variables"]["cron_user"]
        home = Path("/home") / user
        proc = subprocess.Popen(["/usr/sbin/runuser", "-u", user, "--", "sleep", "120"])
        try:
            uid = __import__("pwd").getpwnam(user).pw_uid
            deadline = time.time() + 10
            while time.time() < deadline:
                found = run(["pgrep", "-u", str(uid), "-x", "sleep"], check=False)
                if found.returncode == 0:
                    break
                time.sleep(0.1)
            self.assertEqual(found.returncode, 0, "test process did not start as the cron user")
            self.assertTrue(home.is_dir())
            engine.abandon_lab()
            self.assertFalse(home.exists(), f"{home} left behind")
            self.assertNotEqual(run(["getent", "passwd", user], check=False).returncode, 0)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()


    def test_accounts_cleanup_stops_processes_of_lab_users(self):
        import pwd
        import subprocess
        import time

        for action in ("finish", "abandon"):
            with self.subTest(action=action):
                engine.start_lab("accounts")
                variables = state.load_current()["variables"]
                users = [variables["acct_user"], variables["retired_user"], variables["expired_user"]]
                processes = []
                try:
                    for user in users:
                        processes.append(subprocess.Popen(["/usr/sbin/runuser", "-u", user, "--", "sleep", "120"]))
                        uid = pwd.getpwnam(user).pw_uid
                        deadline = time.time() + 10
                        while time.time() < deadline:
                            if run(["pgrep", "-u", str(uid), "-x", "sleep"], check=False).returncode == 0:
                                break
                            time.sleep(0.1)
                        self.assertEqual(run(["pgrep", "-u", str(uid), "-x", "sleep"], check=False).returncode, 0)
                    if action == "finish":
                        engine.finish_lab()
                    else:
                        engine.abandon_lab()
                    for user in users:
                        self.assertNotEqual(run(["getent", "passwd", user], check=False).returncode, 0, user)
                        self.assertNotEqual(run(["getent", "group", user], check=False).returncode, 0, user)
                        self.assertFalse((Path("/home") / user).exists(), user)
                finally:
                    for proc in processes:
                        if proc.poll() is None:
                            proc.kill()
                        proc.wait()
                    for user in users:
                        if run(["getent", "passwd", user], check=False).returncode == 0:
                            run(["userdel", "-r", user], check=False)

    def test_packages_setup_waits_for_dpkg_lock(self):
        from unittest import mock

        from linux_practice_labs.labs import lab_folders
        from linux_practice_labs.util import CommandError

        folder = next(f for f in lab_folders() if f.name == "12-packages")
        import importlib.util

        spec = importlib.util.spec_from_file_location("lpl_packages_lock_test", folder / "lab.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        locked = CommandError(
            "Command failed (2): dpkg -i x.deb\n"
            "dpkg: error: dpkg frontend lock was locked by /usr/bin/python3.14 process with pid 1957"
        )
        with mock.patch.object(module, "run", side_effect=[locked, None]) as mocked, mock.patch.object(module.time, "sleep"):
            module._install_when_unlocked(Path("/tmp/x.deb"))
            self.assertEqual(mocked.call_count, 2)
        other = CommandError("Command failed (2): dpkg -i x.deb\ndpkg: error: cannot access archive")
        with mock.patch.object(module, "run", side_effect=other) as mocked:
            with self.assertRaises(CommandError):
                module._install_when_unlocked(Path("/tmp/x.deb"))
            self.assertEqual(mocked.call_count, 1)


if __name__ == "__main__":
    unittest.main()
