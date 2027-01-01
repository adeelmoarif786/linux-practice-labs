from __future__ import annotations

import os
import platform
import pwd
import subprocess
import unittest
from pathlib import Path

from linux_practice_labs.remote import (
    lab_known_hosts,
    remote_run,
    remote_write_text,
    server_address,
    server_port,
)
from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    v = cur["variables"]
    answers = Path(cur["workdir"]) / "answers"

    ver = ""
    for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
        if line.startswith("VERSION_ID="):
            ver = line.split("=", 1)[1].strip().strip('"').strip("'")
            break
    (answers / "os-version.txt").write_text(ver + "\n", encoding="utf-8")
    (answers / "arch.txt").write_text(platform.machine() + "\n", encoding="utf-8")
    if partial:
        return

    (answers / "sshd-section.txt").write_text("5\n", encoding="utf-8")
    doc_entries = sorted(p.name for p in Path("/usr/share/doc/openssh-client").iterdir())
    (answers / "ssh-doc.txt").write_text("\n".join(doc_entries) + "\n", encoding="utf-8")

    student = cur["student"]
    info = pwd.getpwnam(student)
    home = Path(info.pw_dir)
    ssh_dir = home / ".ssh"
    ssh_dir.mkdir(mode=0o700, exist_ok=True)
    os.chown(ssh_dir, info.pw_uid, info.pw_gid)

    priv = ssh_dir / v["key_name"]
    pub = ssh_dir / f"{v['key_name']}.pub"
    subprocess.run(
        ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(priv)],
        check=True,
    )
    os.chown(priv, info.pw_uid, info.pw_gid)
    os.chown(pub, info.pw_uid, info.pw_gid)
    os.chmod(priv, 0o600)
    os.chmod(pub, 0o644)

    host = v["remote_host"]
    user = v["remote_user"]
    pub_text = pub.read_text(encoding="utf-8").strip() + "\n"
    remote_run(host, f"install -d -m 700 -o {user} -g {user} /home/{user}/.ssh", check=True)
    remote_write_text(host, f"/home/{user}/.ssh/authorized_keys", pub_text, mode="0600")
    remote_run(host, f"chown {user}:{user} /home/{user}/.ssh/authorized_keys", check=True)

    res = subprocess.run(
        [
            "ssh",
            "-i", str(priv),
            "-p", str(server_port(host)),
            "-o", "BatchMode=yes",
            "-o", "PasswordAuthentication=no",
            "-o", "IdentitiesOnly=yes",
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", f"UserKnownHostsFile={lab_known_hosts()}",
            f"{user}@{server_address(host)}",
            f"cat /home/{user}/server-info.txt",
        ],
        text=True,
        capture_output=True,
        check=True,
    )
    (answers / "servera-report.txt").write_text(res.stdout, encoding="utf-8")


class LabFolderTests(unittest.TestCase):
    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_as_multimachine_lab(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertEqual(lab.id, "ch01-lab")
        self.assertEqual(lab.kind, "lab")
        self.assertEqual(lab.requires_servers, ["servera"])
        self.assertTrue(lab.scenario)
        variables = lab.make_variables(__import__("random").Random(1))
        self.assertIsInstance(variables, dict)
        self.assertTrue(variables["remote_user"].startswith("lplch1"))
        self.assertTrue(variables["key_name"].startswith("lpl_ch01_"))

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)
