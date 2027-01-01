"""Chapter 1 Guided Exercise: Configuring SSH Key-Based Authentication."""

from __future__ import annotations

import os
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


def _remote_reload_sshd(host: str) -> None:
    remote_run(
        host,
        "sshd -t && (systemctl reload ssh 2>/dev/null || systemctl reload sshd 2>/dev/null || true)",
        check=False,
    )


def _setup_remote_ssh_user(host: str, run_id: str, username: str, password: str, marker_path: str, marker_text: str) -> str:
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

    q_user = shlex.quote(username)
    # Ensure user does not already exist
    exists = remote_run(host, f"id {q_user}", check=False)
    if exists.returncode == 0:
        raise RuntimeError(f"User '{username}' already exists on {host}.")

    remote_run(host, f"useradd -m -s /bin/bash {q_user}", check=True)
    remote_run(host, "chpasswd", input_text=f"{username}:{password}\n", check=True)

    remote_write_text(host, marker_path, marker_text + "\n", mode="0644")
    remote_run(host, f"chown {q_user}:{q_user} {shlex.quote(marker_path)}", check=True)

    dropin = f"/etc/ssh/sshd_config.d/00-lpl-ssh-{run_id}.conf"
    # Enable password auth temporarily so the student can run ssh-copy-id.
    has_conf_d = remote_run(host, "test -d /etc/ssh/sshd_config.d", check=False).returncode == 0
    if has_conf_d:
        remote_write_text(
            host,
            dropin,
            f"# Temporary password auth override for Linux Practice Labs ({run_id})\n"
            "PasswordAuthentication yes\n",
            mode="0644",
        )
        test_res = remote_run(host, "sshd -t", check=False)
        if test_res.returncode == 0:
            _remote_reload_sshd(host)
        else:
            remote_run(host, f"rm -f {shlex.quote(dropin)}", check=False)
            dropin = ""
    else:
        dropin = ""
    return dropin


def _cleanup_remote_ssh_user(host: str, username: str, dropin: str) -> None:
    try:
        if dropin:
            remote_run(host, f"rm -f {shlex.quote(dropin)}", check=False)
            _remote_reload_sshd(host)
        if username and username.startswith("lpl"):
            q_user = shlex.quote(username)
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


class Ch01SshGuidedLab(Lab):
    id = "ch01-ssh"
    kind = "guided"
    title = "Guided Exercise: SSH Key-Based Authentication"
    topic = "ch01-ssh"
    difficulty = "beginner"
    requires_servers = ["servera"]
    summary = "Generate an Ed25519 SSH key pair on workstation, copy it to servera with ssh-copy-id, and connect without a password."
    skills = [
        "SSH key pair generation (ssh-keygen)",
        "installing public keys (ssh-copy-id)",
        "key-based SSH authentication to servera",
    ]
    distro_notes = (
        "ssh-keygen, ssh-copy-id, and ~/.ssh/authorized_keys work the same across Ubuntu, Debian, "
        "RHEL, Fedora, SUSE, and Arch. On Ubuntu the SSH daemon service is named ssh, whereas on RHEL and Fedora it is named sshd."
    )
    scenario = (
        "Follow the Chapter 1 SSH Guided Exercise in your study notes. "
        "A dedicated temporary account has been created on servera with a password and no authorized keys yet. "
        "Generate a new Ed25519 key pair on workstation (without overwriting your existing ~/.ssh/id_ed25519), "
        "copy the public key to servera with ssh-copy-id, and verify passwordless login."
    )

    def make_variables(self, rng: random.Random) -> dict[str, Any]:
        tok = token(rng, 4)
        return {
            "remote_host": "servera",
            "remote_user": f"lplssh{tok}",
            "remote_pass": f"LabPass-{tok}",
            "key_name": f"ch01_ed25519_{tok}",
            "welcome_token": f"WELCOME-SERVERA-{tok.upper()}",
            "sshd_dropin": "",
        }

    def setup(self, ctx: LabContext) -> None:
        host = ctx.var("remote_host")
        user = ctx.var("remote_user")
        password = ctx.var("remote_pass")
        marker_path = f"/home/{user}/welcome.txt"

        dropin = _setup_remote_ssh_user(
            host=host,
            run_id=ctx.run_id,
            username=user,
            password=password,
            marker_path=marker_path,
            marker_text=ctx.var("welcome_token"),
        )
        ctx.variables["sshd_dropin"] = dropin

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
        ssh_dir = home / ".ssh"
        key_path = ssh_dir / ctx.var("key_name")
        pub_path = ssh_dir / f"{ctx.var('key_name')}.pub"
        ctx.track("path", path=str(key_path))
        ctx.track("path", path=str(pub_path))

        link = home / "ch01-ssh"
        if not link.exists() and not link.is_symlink():
            link.symlink_to(ctx.workdir)
            info = pwd.getpwnam(ctx.student)
            try:
                os.lchown(link, info.pw_uid, info.pw_gid)
            except OSError:
                pass
            ctx.track("path", path=str(link))

    def cleanup(self, ctx: LabContext) -> None:
        _cleanup_remote_ssh_user(
            host=str(ctx.variables.get("remote_host", "servera")),
            username=str(ctx.variables.get("remote_user", "")),
            dropin=str(ctx.variables.get("sshd_dropin", "")),
        )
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
                title="Generate an Ed25519 SSH key pair on workstation",
                prompt=(
                    f"Create a new passphrase-free Ed25519 SSH key pair at {priv} (and {pub}) "
                    f"using 'ssh-keygen -t ed25519 -N "" -f {priv}'. Do not overwrite ~/.ssh/id_ed25519."
                ),
                skills=["SSH key pair generation (ssh-keygen)"],
                practice="Practise creating named Ed25519 keys with 'ssh-keygen -t ed25519 -f ~/.ssh/<name>' and checking 600 permissions.",
                hints=[
                    "Use ssh-keygen with -t ed25519 and -f to choose the output path.",
                    f"Run: ssh-keygen -t ed25519 -N "" -f {priv}",
                ],
            ),
            Task(
                number=2,
                title="Copy the public key to servera with ssh-copy-id",
                prompt=(
                    f"Install {pub} into {user}@servera using ssh-copy-id. "
                    f"When prompted for the password for {user}, enter: {password}"
                ),
                skills=["installing public keys (ssh-copy-id)"],
                practice="Practise 'ssh-copy-id -i ~/.ssh/<key>.pub <user>@<host>' and verify ~/.ssh/authorized_keys on the remote server.",
                hints=[
                    "Pass -i with your .pub file to ssh-copy-id so it installs the new key instead of your default key.",
                    f"Run: ssh-copy-id -i {pub} {user}@servera",
                ],
            ),
            Task(
                number=3,
                title="Connect to servera with your new key and read welcome.txt",
                prompt=(
                    f"Use 'ssh -i {priv} {user}@servera cat welcome.txt' to read the remote welcome file "
                    f"without entering a password, and save its output to {answers / 'remote-check.txt'}."
                ),
                skills=["key-based SSH authentication to servera"],
                practice="Practise 'ssh -i ~/.ssh/<key> <user>@<host> <command>' and verify passwordless login works.",
                hints=[
                    "Use -i to tell ssh which private key to use, and redirect the command output with '>'.",
                    f"Run: ssh -i {priv} {user}@servera cat welcome.txt > {answers / 'remote-check.txt'}",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        priv, pub = self._key_paths(ctx)
        host = ctx.var("remote_host")
        user = ctx.var("remote_user")
        answers = ctx.workdir / "answers"

        if number == 1:
            if not priv.is_file() or not pub.is_file():
                return Grade(False, f"Expected both {priv} and {pub} to exist.")
            mode = priv.stat().st_mode & 0o777
            if mode & 0o077:
                return Grade(False, f"Private key {priv} permissions are {oct(mode)}; must not be group/world accessible (0600).")
            pub_text = pub.read_text(encoding="utf-8", errors="replace").strip()
            if not pub_text.startswith("ssh-ed25519 "):
                return Grade(False, f"{pub} does not look like an ssh-ed25519 public key.")
            return Grade(True, f"Ed25519 key pair {priv} exists with safe permissions.")

        if number == 2:
            if not pub.is_file():
                return Grade(False, f"Public key {pub} does not exist yet.")
            pub_parts = pub.read_text(encoding="utf-8", errors="replace").strip().split()
            if len(pub_parts) < 2:
                return Grade(False, f"Public key {pub} is malformed.")
            key_blob = pub_parts[1]
            auth_keys = remote_read_text(host, f"/home/{user}/.ssh/authorized_keys")
            if not auth_keys or key_blob not in auth_keys:
                return Grade(False, f"Your public key was not found in /home/{user}/.ssh/authorized_keys on {host}.")
            return Grade(True, f"Public key is installed in /home/{user}/.ssh/authorized_keys on {host}.")

        if number == 3:
            target = answers / "remote-check.txt"
            if not target.is_file():
                return Grade(False, f"{target} does not exist.")
            actual = target.read_text(encoding="utf-8", errors="replace").strip()
            expected = str(ctx.var("welcome_token"))
            if actual != expected:
                return Grade(False, f"{target} does not contain the expected token from servera.")
            if not priv.is_file():
                return Grade(False, f"Private key {priv} is missing.")
            # Verify passwordless key login actually works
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
                    "cat welcome.txt",
                ],
                check=False,
                timeout=15,
            )
            if res.returncode != 0 or expected not in res.stdout:
                detail = (res.stderr or res.stdout).strip()
                return Grade(False, f"Passwordless SSH login with {priv} to {user}@{host} failed: {detail}")
            return Grade(True, f"Passwordless SSH login to {user}@{host} works and remote-check.txt matches.")

        raise ValueError(f"Unknown task {number}")
