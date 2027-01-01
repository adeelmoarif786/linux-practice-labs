"""Chapter 1 Lab: Accessing the Command Line, Getting Help, and SSH Keys."""

from __future__ import annotations

import os
import platform
import pwd
import random
import shlex
from pathlib import Path
from typing import Any

from linux_practice_labs.labs.base import (
    Grade,
    Lab,
    LabContext,
    Task,
    chown_student,
    token,
)
from linux_practice_labs.remote import (
    RemoteError,
    lab_known_hosts,
    lab_ssh_key,
    remote_read_text,
    remote_run,
    remote_write_text,
    server_address,
    server_port,
)
from linux_practice_labs.util import run


def _os_version_id() -> str:
    for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
        if line.startswith("VERSION_ID="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def _remote_reload_sshd(host: str) -> None:
    remote_run(
        host,
        "sshd -t && (systemctl reload ssh 2>/dev/null || systemctl reload sshd 2>/dev/null || true)",
        check=False,
    )


class Ch01Lab(Lab):
    id = "ch01-lab"
    kind = "lab"
    title = "Chapter 1 Lab: Command Line, Help, and SSH Keys"
    topic = "ch01-access"
    difficulty = "beginner"
    requires_servers = ["servera"]
    summary = "Combine command-line inspection, Ubuntu help tools (man, --help, /usr/share/doc), and SSH key-based login to servera."
    skills = [
        "inspecting system info (/etc/os-release, uname)",
        "man sections and /usr/share/doc",
        "SSH key pair setup and ssh-copy-id",
        "running remote commands over key-based SSH",
    ]
    distro_notes = (
        "/etc/os-release, uname, man, /usr/share/doc, ssh-keygen, and ssh-copy-id work the same "
        "on Ubuntu, Debian, RHEL, Fedora, SUSE, and Arch. On RHEL/Fedora the SSH service is sshd rather than ssh."
    )
    scenario = (
        "You are onboarding onto a new Ubuntu workstation and need to verify the local system, "
        "check OpenSSH documentation, and set up key-based SSH access to a temporary account on servera "
        "to collect a status report."
    )

    def make_variables(self, rng: random.Random) -> dict[str, Any]:
        tok = token(rng, 4)
        return {
            "remote_host": "servera",
            "remote_user": f"lplch1{tok}",
            "remote_pass": f"Ch01Pass-{tok}",
            "key_name": f"lpl_ch01_{tok}",
            "report_token": f"SERVERA-REPORT-{tok.upper()}",
            "sshd_dropin": "",
        }

    def setup(self, ctx: LabContext) -> None:
        host = ctx.var("remote_host")
        user = ctx.var("remote_user")
        password = ctx.var("remote_pass")

        if not lab_ssh_key().is_file():
            raise RuntimeError(
                f"Lab SSH key {lab_ssh_key()} is missing. "
                "Set up the three-machine environment and run 'sudo lab env check' first."
            )
        try:
            remote_run(host, "true", timeout=10, check=True)
        except (RemoteError, OSError) as exc:
            raise RuntimeError(
                f"{host} is not reachable over SSH. Start {host} and run 'sudo lab env check' first. ({exc})"
            ) from exc

        q_user = shlex.quote(user)
        if remote_run(host, f"id {q_user}", check=False).returncode == 0:
            raise RuntimeError(f"User '{user}' already exists on {host}.")

        remote_run(host, f"useradd -m -s /bin/bash {q_user}", check=True)
        remote_run(host, "chpasswd", input_text=f"{user}:{password}\n", check=True)

        info_path = f"/home/{user}/server-info.txt"
        remote_write_text(host, info_path, f"{ctx.var('report_token')}\n", mode="0644")
        remote_run(host, f"chown {q_user}:{q_user} {shlex.quote(info_path)}", check=True)

        dropin = f"/etc/ssh/sshd_config.d/00-lpl-ssh-{ctx.run_id}.conf"
        if remote_run(host, "test -d /etc/ssh/sshd_config.d", check=False).returncode == 0:
            remote_write_text(
                host,
                dropin,
                f"# Temporary password auth override for Linux Practice Labs ({ctx.run_id})\n"
                "PasswordAuthentication yes\n",
                mode="0644",
            )
            if remote_run(host, "sshd -t", check=False).returncode == 0:
                _remote_reload_sshd(host)
                ctx.variables["sshd_dropin"] = dropin
            else:
                remote_run(host, f"rm -f {shlex.quote(dropin)}", check=False)

        answers = ctx.workdir / "answers"
        answers.mkdir(parents=True, exist_ok=True)
        (ctx.workdir / "README.txt").write_text(
            self.data_text(
                "README.txt",
                workdir=ctx.workdir,
                remote_user=user,
                remote_pass=password,
                key_name=ctx.var("key_name"),
            ),
            encoding="utf-8",
        )
        chown_student(ctx.workdir, ctx.student)

        home = Path(pwd.getpwnam(ctx.student).pw_dir)
        ctx.track("path", path=str(home / ".ssh" / ctx.var("key_name")))
        ctx.track("path", path=str(home / ".ssh" / f"{ctx.var('key_name')}.pub"))

    def cleanup(self, ctx: LabContext) -> None:
        host = str(ctx.variables.get("remote_host", "servera"))
        user = str(ctx.variables.get("remote_user", ""))
        dropin = str(ctx.variables.get("sshd_dropin", ""))
        try:
            if dropin:
                remote_run(host, f"rm -f {shlex.quote(dropin)}", check=False)
                _remote_reload_sshd(host)
            if user and user.startswith("lpl"):
                q_user = shlex.quote(user)
                remote_run(
                    host,
                    f"pkill -9 -u {q_user} 2>/dev/null || true; sleep 0.2; "
                    f"userdel -r {q_user} 2>/dev/null || userdel {q_user} 2>/dev/null || true; "
                    f"groupdel {q_user} 2>/dev/null || true; "
                    f"rm -rf /home/{q_user}",
                    check=False,
                )
        except Exception:
            pass
        super().cleanup(ctx)

    def _key_paths(self, ctx: LabContext) -> tuple[Path, Path]:
        home = Path(pwd.getpwnam(ctx.student).pw_dir)
        priv = home / ".ssh" / ctx.var("key_name")
        pub = home / ".ssh" / f"{ctx.var('key_name')}.pub"
        return priv, pub

    def tasks(self, ctx: LabContext) -> list[Task]:
        priv, pub = self._key_paths(ctx)
        user = ctx.var("remote_user")
        password = ctx.var("remote_pass")
        answers = ctx.workdir / "answers"
        return [
            Task(
                number=1,
                title="Record the workstation OS version and architecture",
                prompt=(
                    f"Read /etc/os-release and write the VERSION_ID value (for example 26.04) to {answers / 'os-version.txt'}. "
                    f"Then use 'uname --help' to find the machine hardware name option (-m) and write 'uname -m' output to {answers / 'arch.txt'}."
                ),
                skills=["inspecting system info (/etc/os-release, uname)"],
                practice="Review 'cat /etc/os-release' and 'uname --help' / 'uname -m'.",
                hints=[
                    "Check VERSION_ID in /etc/os-release and run 'uname -m'.",
                    f"Write only the version number (no quotes) to {answers / 'os-version.txt'} and run: uname -m > {answers / 'arch.txt'}",
                ],
            ),
            Task(
                number=2,
                title="Use man and /usr/share/doc for OpenSSH documentation",
                prompt=(
                    f"Find which manual section documents sshd_config and write that section number to {answers / 'sshd-section.txt'}. "
                    f"Also list /usr/share/doc/openssh-client into {answers / 'ssh-doc.txt'}."
                ),
                skills=["man sections and /usr/share/doc"],
                practice="Practise checking configuration file man sections (section 5) and browsing /usr/share/doc/<package>.",
                hints=[
                    "Configuration file formats live in manual section 5 (check 'man 5 sshd_config').",
                    f"Run: echo 5 > {answers / 'sshd-section.txt'} && ls /usr/share/doc/openssh-client > {answers / 'ssh-doc.txt'}",
                ],
            ),
            Task(
                number=3,
                title="Create a dedicated Ed25519 key pair and install it on servera",
                prompt=(
                    f"Generate a passphrase-free Ed25519 key pair at {priv} and copy {pub} to {user}@servera "
                    f"using ssh-copy-id (password: {password}). Do not overwrite ~/.ssh/id_ed25519."
                ),
                skills=["SSH key pair setup and ssh-copy-id"],
                practice="Practise 'ssh-keygen -t ed25519 -f ~/.ssh/<name>' followed by 'ssh-copy-id -i ~/.ssh/<name>.pub <user>@servera'.",
                hints=[
                    f"Generate the key with 'ssh-keygen -t ed25519 -N "" -f {priv}'.",
                    f"Install the key with 'ssh-copy-id -i {pub} {user}@servera'.",
                ],
            ),
            Task(
                number=4,
                title="Collect the remote report from servera over key-based SSH",
                prompt=(
                    f"Connect to {user}@servera using {priv} without a password, read /home/{user}/server-info.txt, "
                    f"and save its content to {answers / 'servera-report.txt'}."
                ),
                skills=["running remote commands over key-based SSH"],
                practice="Practise running single remote commands with 'ssh -i ~/.ssh/<key> <user>@servera <command>'.",
                hints=[
                    "Pass -i with your private key path and redirect stdout into answers/servera-report.txt.",
                    f"Run: ssh -i {priv} {user}@servera cat /home/{user}/server-info.txt > {answers / 'servera-report.txt'}",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        priv, pub = self._key_paths(ctx)
        host = ctx.var("remote_host")
        user = ctx.var("remote_user")
        answers = ctx.workdir / "answers"

        if number == 1:
            ver_file = answers / "os-version.txt"
            arch_file = answers / "arch.txt"
            if not ver_file.is_file() or not arch_file.is_file():
                return Grade(False, "Both os-version.txt and arch.txt must exist in answers/.")
            expected_ver = _os_version_id()
            expected_arch = platform.machine()
            actual_ver = ver_file.read_text(encoding="utf-8", errors="replace").strip().strip('"')
            actual_arch = arch_file.read_text(encoding="utf-8", errors="replace").strip()
            if actual_ver != expected_ver:
                return Grade(False, f"Expected VERSION_ID '{expected_ver}' in os-version.txt, found '{actual_ver}'.")
            if actual_arch != expected_arch:
                return Grade(False, f"Expected '{expected_arch}' in arch.txt, found '{actual_arch}'.")
            return Grade(True, f"os-version.txt ({expected_ver}) and arch.txt ({expected_arch}) are correct.")

        if number == 2:
            sec_file = answers / "sshd-section.txt"
            doc_file = answers / "ssh-doc.txt"
            if not sec_file.is_file() or not doc_file.is_file():
                return Grade(False, "Both sshd-section.txt and ssh-doc.txt must exist in answers/.")
            actual_sec = sec_file.read_text(encoding="utf-8", errors="replace").strip()
            if actual_sec != "5":
                return Grade(False, f"Expected '5' in sshd-section.txt, found '{actual_sec}'.")
            doc_lines = {line.strip() for line in doc_file.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()}
            if "copyright" not in doc_lines:
                return Grade(False, "ssh-doc.txt does not list 'copyright' from /usr/share/doc/openssh-client.")
            return Grade(True, "sshd_config section (5) and /usr/share/doc/openssh-client listing are correct.")

        if number == 3:
            if not priv.is_file() or not pub.is_file():
                return Grade(False, f"Expected both {priv} and {pub} to exist.")
            mode = priv.stat().st_mode & 0o777
            if mode & 0o077:
                return Grade(False, f"Private key {priv} permissions are {oct(mode)}; must be 0600.")
            pub_parts = pub.read_text(encoding="utf-8", errors="replace").strip().split()
            if len(pub_parts) < 2 or pub_parts[0] != "ssh-ed25519":
                return Grade(False, f"{pub} is not a valid ssh-ed25519 public key.")
            auth_keys = remote_read_text(host, f"/home/{user}/.ssh/authorized_keys")
            if not auth_keys or pub_parts[1] not in auth_keys:
                return Grade(False, f"Your public key is not in /home/{user}/.ssh/authorized_keys on {host}.")
            res = run(
                [
                    "ssh",
                    "-i", str(priv),
                    "-p", str(server_port(host)),
                    "-o", "BatchMode=yes",
                    "-o", "PasswordAuthentication=no",
                    "-o", "IdentitiesOnly=yes",
                    "-o", "StrictHostKeyChecking=accept-new",
                    "-o", f"UserKnownHostsFile={lab_known_hosts()}",
                    "-o", "ConnectTimeout=10",
                    "-o", "LogLevel=ERROR",
                    f"{user}@{server_address(host)}",
                    "true",
                ],
                check=False,
                timeout=15,
            )
            if res.returncode != 0:
                detail = (res.stderr or res.stdout).strip()
                return Grade(False, f"Passwordless SSH login to {user}@{host} failed: {detail}")
            return Grade(True, f"Dedicated Ed25519 key pair works for passwordless login to {user}@{host}.")

        if number == 4:
            rep_file = answers / "servera-report.txt"
            if not rep_file.is_file():
                return Grade(False, f"{rep_file} does not exist.")
            actual = rep_file.read_text(encoding="utf-8", errors="replace").strip()
            expected = str(ctx.var("report_token"))
            if actual != expected:
                return Grade(False, f"{rep_file} does not contain the expected report token from servera.")
            return Grade(True, "servera-report.txt contains the report collected from servera.")

        raise ValueError(f"Unknown task {number}")
