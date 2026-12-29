"""Small helpers shared by the CLI, labs, and graders.

Graders inspect system state. They never execute files written by the student.
"""

from __future__ import annotations

import json
import os
import pwd
import grp
import stat
import subprocess
from pathlib import Path
from typing import Iterable, Sequence


class CommandError(RuntimeError):
    """A required system command failed."""


def run(
    args: Sequence[str],
    *,
    check: bool = True,
    input_text: str | None = None,
    timeout: int = 60,
) -> subprocess.CompletedProcess[str]:
    """Run a command with an argument list. Never uses a shell."""
    try:
        completed = subprocess.run(
            list(args),
            check=False,
            text=True,
            capture_output=True,
            input=input_text,
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise CommandError(f"Command not found: {args[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise CommandError(f"Command timed out: {' '.join(args)}") from exc
    if check and completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        raise CommandError(
            f"Command failed ({completed.returncode}): {' '.join(args)}"
            + (f"\n{detail}" if detail else "")
        )
    return completed


def read_text(path: str | Path) -> str | None:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def write_root_file(path: str | Path, content: str, mode: int = 0o644) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    os.chmod(target, mode)


def user_exists(name: str) -> bool:
    try:
        pwd.getpwnam(name)
        return True
    except KeyError:
        return False


def group_exists(name: str) -> bool:
    try:
        grp.getgrnam(name)
        return True
    except KeyError:
        return False


def user_info(name: str) -> pwd.struct_passwd | None:
    try:
        return pwd.getpwnam(name)
    except KeyError:
        return None


def group_members(name: str) -> set[str]:
    try:
        group = grp.getgrnam(name)
    except KeyError:
        return set()
    members = set(group.gr_mem)
    for entry in pwd.getpwall():
        if entry.pw_gid == group.gr_gid:
            members.add(entry.pw_name)
    return members


def file_mode(path: str | Path) -> int | None:
    try:
        return stat.S_IMODE(os.stat(path, follow_symlinks=False).st_mode)
    except OSError:
        return None


def owner_names(path: str | Path) -> tuple[str, str] | None:
    try:
        info = os.stat(path, follow_symlinks=False)
        return pwd.getpwuid(info.st_uid).pw_name, grp.getgrgid(info.st_gid).gr_name
    except (OSError, KeyError):
        return None


def is_mountpoint(path: str | Path) -> bool:
    target = os.path.realpath(path)
    try:
        with open("/proc/self/mountinfo", encoding="utf-8") as handle:
            for line in handle:
                parts = line.split()
                if len(parts) >= 5 and parts[4] == target:
                    return True
    except OSError:
        return False
    return False


def mount_source(path: str | Path) -> str | None:
    target = os.path.realpath(path)
    try:
        with open("/proc/self/mountinfo", encoding="utf-8") as handle:
            for line in handle:
                parts = line.split()
                if len(parts) >= 10 and parts[4] == target:
                    # mountinfo ends with: ... - fstype source superopts
                    try:
                        dash = parts.index("-")
                        return parts[dash + 2]
                    except (ValueError, IndexError):
                        return None
    except OSError:
        return None
    return None


def mount_fstype(path: str | Path) -> str | None:
    target = os.path.realpath(path)
    try:
        with open("/proc/self/mountinfo", encoding="utf-8") as handle:
            for line in handle:
                parts = line.split()
                if len(parts) >= 10 and parts[4] == target:
                    try:
                        dash = parts.index("-")
                        return parts[dash + 1]
                    except (ValueError, IndexError):
                        return None
    except OSError:
        return None
    return None


def loop_devices_for(backing_file: str | Path) -> list[str]:
    wanted = os.path.realpath(backing_file)
    completed = run(["losetup", "-J"], check=False)
    if completed.returncode != 0 or not completed.stdout.strip():
        # Older losetup may not support JSON; fall back to plain listing.
        plain = run(["losetup", "-a"], check=False)
        devices = []
        for line in plain.stdout.splitlines():
            if wanted in line or str(backing_file) in line:
                devices.append(line.split(":", 1)[0].strip())
        return devices
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return []
    devices = []
    for item in payload.get("loopdevices", []):
        back = item.get("back-file") or item.get("back_file") or ""
        if back and os.path.realpath(back) == wanted:
            devices.append(item.get("name"))
    return [device for device in devices if device]


def path_is_under(path: str | Path, root: str | Path) -> bool:
    try:
        Path(path).resolve().relative_to(Path(root).resolve())
        return True
    except (OSError, ValueError):
        return False


def sorted_lines(text: str) -> list[str]:
    return sorted(line.strip() for line in text.splitlines() if line.strip())


def unique(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered
