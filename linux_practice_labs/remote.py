"""Remote execution helpers for multi-machine labs (servera, serverb).

Future multi-machine labs run on workstation and use these helpers to set up,
grade, and clean up state on servera and serverb over SSH as root using a
dedicated lab-only keypair (/etc/linux-practice-labs/lab_root_ed25519).
"""

from __future__ import annotations

import os
import shlex
import socket
import subprocess
from pathlib import Path
from typing import Sequence

DEFAULT_SERVERS: dict[str, str] = {
    "servera": "172.25.250.10",
    "serverb": "172.25.250.11",
}

DEFAULT_KEY_PATH = Path("/etc/linux-practice-labs/lab_root_ed25519")
DEFAULT_KNOWN_HOSTS = Path("/var/lib/linux-practice-labs/known_hosts")


class RemoteError(RuntimeError):
    """Raised when a remote lab host cannot be reached or a command fails."""


def lab_ssh_key() -> Path:
    override = os.environ.get("LINUX_PRACTICE_LABS_SSH_KEY")
    return Path(override) if override else DEFAULT_KEY_PATH


def lab_known_hosts() -> Path:
    override = os.environ.get("LINUX_PRACTICE_LABS_KNOWN_HOSTS")
    return Path(override) if override else DEFAULT_KNOWN_HOSTS


def server_address(host: str) -> str:
    env_key = f"LINUX_PRACTICE_LABS_{host.upper()}_HOST"
    if os.environ.get(env_key):
        return os.environ[env_key]
    return DEFAULT_SERVERS.get(host, host)


def server_port(host: str) -> int:
    env_key = f"LINUX_PRACTICE_LABS_{host.upper()}_PORT"
    if os.environ.get(env_key):
        return int(os.environ[env_key])
    return 22


def _ssh_base_args(host: str, *, key_path: Path | None = None, timeout: int = 10) -> list[str]:
    key = key_path or lab_ssh_key()
    known = lab_known_hosts()
    known.parent.mkdir(parents=True, exist_ok=True)
    port = server_port(host)
    return [
        "ssh",
        "-i",
        str(key),
        "-p",
        str(port),
        "-o",
        "BatchMode=yes",
        "-o",
        "IdentitiesOnly=yes",
        "-o",
        "PasswordAuthentication=no",
        "-o",
        "StrictHostKeyChecking=accept-new",
        "-o",
        f"UserKnownHostsFile={known}",
        "-o",
        f"ConnectTimeout={timeout}",
        "-o",
        "LogLevel=ERROR",
        f"root@{server_address(host)}",
    ]


def remote_run(
    host: str,
    command: str | Sequence[str],
    *,
    timeout: int = 30,
    check: bool = True,
    input_text: str | None = None,
    key_path: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a command as root on servera or serverb over SSH."""
    cmd_str = command if isinstance(command, str) else " ".join(shlex.quote(str(a)) for a in command)
    args = _ssh_base_args(host, key_path=key_path, timeout=min(timeout, 10)) + [cmd_str]
    completed = subprocess.run(
        args,
        input=input_text,
        text=True,
        capture_output=True,
        timeout=timeout,
        check=False,
    )
    if check and completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise RemoteError(f"Remote command on {host} failed (exit {completed.returncode}): {detail}")
    return completed


def remote_write_text(
    host: str,
    remote_path: str,
    content: str,
    *,
    mode: str | None = None,
    timeout: int = 30,
) -> None:
    """Write UTF-8 text to a file on a lab server."""
    qpath = shlex.quote(remote_path)
    qdir = shlex.quote(str(Path(remote_path).parent))
    script = f"mkdir -p {qdir} && cat > {qpath}"
    if mode:
        script += f" && chmod {shlex.quote(mode)} {qpath}"
    remote_run(host, script, input_text=content, timeout=timeout, check=True)


def remote_read_text(host: str, remote_path: str, *, timeout: int = 15) -> str | None:
    """Read a UTF-8 file from a lab server, returning None if absent."""
    qpath = shlex.quote(remote_path)
    res = remote_run(host, f"test -f {qpath} && cat {qpath}", timeout=timeout, check=False)
    if res.returncode != 0:
        return None
    return res.stdout


def check_environment(hosts: Sequence[str] = ("servera", "serverb")) -> tuple[bool, str]:
    """Verify the multi-machine lab environment from workstation."""
    lines = ["Multi-machine lab environment check", ""]
    all_ok = True

    key = lab_ssh_key()
    if not key.is_file():
        lines.append(f"Lab SSH key: MISSING ({key})")
        lines.append("  Run the host environment setup and configure workstation first.")
        return False, "\n".join(lines)

    mode = key.stat().st_mode & 0o777
    if mode & 0o077:
        lines.append(f"Lab SSH key: WARN ({key} has mode {oct(mode)}, expected 0600)")
        all_ok = False
    else:
        lines.append(f"Lab SSH key: OK ({key}, mode {oct(mode)})")

    for host in hosts:
        expected_ip = DEFAULT_SERVERS.get(host)
        target = server_address(host)
        try:
            resolved = socket.gethostbyname(host)
        except OSError:
            resolved = None

        if resolved:
            if expected_ip and resolved != expected_ip and target == expected_ip:
                lines.append(f"{host} name resolution: WARN ({host} -> {resolved}, expected {expected_ip})")
            else:
                lines.append(f"{host} name resolution: OK ({host} -> {resolved})")
        else:
            lines.append(f"{host} name resolution: FAIL ({host} not in /etc/hosts or DNS)")
            all_ok = False

        try:
            res = remote_run(
                host,
                """hostname && awk -F= '/^PRETTY_NAME=/{gsub(/"/,"",$2); print $2}' /etc/os-release && free -m | awk '/^Mem:/{print $3"/"$2" MB"}'""",
                timeout=10,
                check=False,
            )
            if res.returncode == 0:
                parts = [p.strip() for p in res.stdout.splitlines() if p.strip()]
                detail = ", ".join(parts) if parts else "connected"
                lines.append(f"{host} SSH (root): OK ({detail})")
            else:
                err = (res.stderr or res.stdout).strip().splitlines()[-1:] or ["connection failed"]
                lines.append(f"{host} SSH (root): FAIL ({err[0]})")
                all_ok = False
        except Exception as exc:
            lines.append(f"{host} SSH (root): FAIL ({exc})")
            all_ok = False

    lines.append("")
    lines.append("Result: ready" if all_ok else "Result: not ready")
    return all_ok, "\n".join(lines)
