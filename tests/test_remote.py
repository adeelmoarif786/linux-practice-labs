"""Unit tests for linux_practice_labs.remote and 'lab env check'."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from linux_practice_labs import cli, remote


class TestRemoteHelpers(unittest.TestCase):
    def test_default_server_addresses_and_overrides(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("LINUX_PRACTICE_LABS_SERVERA_HOST", None)
            os.environ.pop("LINUX_PRACTICE_LABS_SERVERA_PORT", None)
            self.assertEqual(remote.server_address("servera"), "172.25.250.10")
            self.assertEqual(remote.server_address("serverb"), "172.25.250.11")
            self.assertEqual(remote.server_port("servera"), 22)

        with mock.patch.dict(
            os.environ,
            {
                "LINUX_PRACTICE_LABS_SERVERA_HOST": "127.0.0.1",
                "LINUX_PRACTICE_LABS_SERVERA_PORT": "2201",
            },
        ):
            self.assertEqual(remote.server_address("servera"), "127.0.0.1")
            self.assertEqual(remote.server_port("servera"), 2201)

    def test_remote_run_builds_safe_ssh_argv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            key = Path(tmp) / "lab_root_ed25519"
            known = Path(tmp) / "known_hosts"
            key.write_text("dummy", encoding="utf-8")
            os.chmod(key, 0o600)

            fake_cp = subprocess.CompletedProcess(["ssh"], 0, stdout="servera\n", stderr="")
            with mock.patch.dict(
                os.environ,
                {"LINUX_PRACTICE_LABS_KNOWN_HOSTS": str(known)},
            ), mock.patch("subprocess.run", return_value=fake_cp) as mocked:
                res = remote.remote_run("servera", ["uname", "-n"], key_path=key, timeout=15)

            self.assertEqual(res.stdout, "servera\n")
            argv = mocked.call_args.args[0]
            self.assertEqual(argv[0], "ssh")
            self.assertIn(str(key), argv)
            self.assertIn("root@172.25.250.10", argv)
            self.assertEqual(argv[-1], "uname -n")

    def test_remote_run_raises_on_nonzero_exit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            key = Path(tmp) / "lab_root_ed25519"
            known = Path(tmp) / "known_hosts"
            key.write_text("dummy", encoding="utf-8")
            os.chmod(key, 0o600)

            fake_cp = subprocess.CompletedProcess(["ssh"], 255, stdout="", stderr="Connection refused")
            with mock.patch.dict(
                os.environ,
                {"LINUX_PRACTICE_LABS_KNOWN_HOSTS": str(known)},
            ), mock.patch("subprocess.run", return_value=fake_cp):
                with self.assertRaises(remote.RemoteError):
                    remote.remote_run("servera", ["true"], key_path=key)

    def test_remote_write_and_read_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            key = Path(tmp) / "lab_root_ed25519"
            known = Path(tmp) / "known_hosts"
            key.write_text("dummy", encoding="utf-8")
            os.chmod(key, 0o600)

            fake_cp = subprocess.CompletedProcess(["ssh"], 0, stdout="hello\n", stderr="")
            with mock.patch.dict(
                os.environ,
                {
                    "LINUX_PRACTICE_LABS_SSH_KEY": str(key),
                    "LINUX_PRACTICE_LABS_KNOWN_HOSTS": str(known),
                },
            ), mock.patch("subprocess.run", return_value=fake_cp) as mocked:
                remote.remote_write_text("serverb", "/tmp/test.conf", "hello\n", mode="0600")
                self.assertEqual(mocked.call_args.kwargs["input"], "hello\n")
                out = remote.remote_read_text("serverb", "/tmp/test.conf")
                self.assertEqual(out, "hello\n")

    def test_check_environment_reports_missing_key(self) -> None:
        with mock.patch.dict(
            os.environ,
            {"LINUX_PRACTICE_LABS_SSH_KEY": "/nonexistent/lpl_key"},
        ):
            ok, report = remote.check_environment()
        self.assertFalse(ok)
        self.assertIn("MISSING", report)

    def test_check_environment_warns_on_open_key_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            key = Path(tmp) / "lab_root_ed25519"
            known = Path(tmp) / "known_hosts"
            key.write_text("dummy", encoding="utf-8")
            os.chmod(key, 0o644)

            fake_cp = subprocess.CompletedProcess(
                ["ssh"], 0, stdout="servera\nUbuntu 26.04.1 LTS\n120/980 MB\n", stderr=""
            )
            with mock.patch.dict(
                os.environ,
                {
                    "LINUX_PRACTICE_LABS_SSH_KEY": str(key),
                    "LINUX_PRACTICE_LABS_KNOWN_HOSTS": str(known),
                },
            ), mock.patch("socket.gethostbyname", return_value="172.25.250.10"), mock.patch(
                "subprocess.run", return_value=fake_cp
            ):
                ok, report = remote.check_environment(hosts=("servera",))
        self.assertFalse(ok)
        self.assertIn("WARN", report)

    def test_cli_env_check_exit_codes(self) -> None:
        with mock.patch("os.geteuid", return_value=0), mock.patch.object(
            remote, "check_environment", return_value=(True, "Result: ready")
        ):
            self.assertEqual(cli.main(["env", "check"]), 0)

        with mock.patch("os.geteuid", return_value=0), mock.patch.object(
            remote, "check_environment", return_value=(False, "Result: not ready")
        ):
            self.assertEqual(cli.main(["env", "check"]), 1)


if __name__ == "__main__":
    unittest.main()
