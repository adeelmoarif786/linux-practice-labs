"""Lab interface and shared grading helpers."""

from __future__ import annotations

import os
import pwd
import random
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from linux_practice_labs.util import run, user_exists, group_exists


HINT_PENALTY = 5


@dataclass
class Task:
    number: int
    title: str
    prompt: str
    skills: list[str]
    practice: str
    hints: list[str]


@dataclass
class Grade:
    passed: bool
    explanation: str


@dataclass
class LabContext:
    lab_id: str
    run_id: str
    student: str
    workdir: Path
    variables: dict[str, Any]
    resources: list[dict[str, Any]] = field(default_factory=list)

    def track(self, kind: str, **fields: Any) -> None:
        entry = {"type": kind, **fields}
        if entry not in self.resources:
            self.resources.append(entry)

    def var(self, key: str) -> Any:
        return self.variables[key]


class Lab:
    id: str = ""
    title: str = ""
    topic: str = ""
    difficulty: str = "beginner"
    summary: str = ""
    skills: list[str] = []
    distro_notes: str = ""
    root_reason: str = "This lab creates temporary system resources and grades the real machine state."
    scenario: str = ""
    # Set by discovery to the lab's own folder, which holds its data/ directory.
    folder: Path | None = None

    @property
    def data_dir(self) -> Path:
        """The data/ directory that holds this lab's static seed files."""
        base = self.folder if self.folder is not None else Path(__file__).resolve().parent
        return Path(base) / "data"

    def data_text(self, name: str, **values: object) -> str:
        """Read a seed file from data/ and fill in {{placeholders}} for this run."""
        text = (self.data_dir / name).read_text(encoding="utf-8")
        for key, value in values.items():
            text = text.replace("{{" + key + "}}", str(value))
        return text

    def make_variables(self, rng: random.Random) -> dict[str, Any]:
        raise NotImplementedError

    def setup(self, ctx: LabContext) -> None:
        raise NotImplementedError

    def tasks(self, ctx: LabContext) -> list[Task]:
        raise NotImplementedError

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        raise NotImplementedError

    def restore(self, ctx: LabContext) -> None:
        """Re-attach lab resources that disappear after a reboot."""
        return None

    def cleanup(self, ctx: LabContext) -> None:
        cleanup_resources(ctx.resources)


def token(rng: random.Random, length: int = 4) -> str:
    alphabet = "abcdefghijkmnopqrstuvwxyz23456789"
    return "".join(rng.choice(alphabet) for _ in range(length))


def ensure_absent_user(name: str) -> None:
    if user_exists(name):
        raise RuntimeError(
            f"User '{name}' already exists. The lab will not change existing accounts."
        )


def ensure_absent_group(name: str) -> None:
    if group_exists(name):
        raise RuntimeError(
            f"Group '{name}' already exists. The lab will not change existing groups."
        )


def ensure_absent_path(path: Path) -> None:
    if path.exists():
        raise RuntimeError(
            f"Path '{path}' already exists. The lab will not reuse or replace it."
        )


def student_owner(student: str) -> str:
    # The student's primary group does not have to have the same name as the user.
    info = pwd.getpwnam(student)
    return f"{info.pw_uid}:{info.pw_gid}"


def chown_student(path: Path, student: str) -> None:
    run(["chown", "-R", student_owner(student), str(path)])


def cleanup_resources(resources: list[dict[str, Any]]) -> None:
    """Release tracked resources. Safe to call more than once."""
    # Reverse order: dependents first.
    for entry in reversed(resources):
        kind = entry.get("type")
        try:
            if kind == "process":
                _cleanup_process(entry)
            elif kind == "mount":
                _cleanup_mount(entry)
            elif kind == "lv":
                _cleanup_lv(entry)
            elif kind == "vg":
                _cleanup_vg(entry)
            elif kind == "pv":
                _cleanup_pv(entry)
            elif kind == "loop":
                _cleanup_loop(entry)
            elif kind == "netns":
                _cleanup_netns(entry)
            elif kind == "sudoers":
                _cleanup_path(entry.get("path"))
            elif kind == "user":
                _cleanup_user(entry)
            elif kind == "group":
                _cleanup_group(entry)
            elif kind == "path":
                _cleanup_path(entry.get("path"))
        except Exception:
            # Cleanup must keep going so one failure does not leave the rest behind.
            continue

    # Second pass for mounts and loops that were busy on the first try.
    for entry in reversed(resources):
        kind = entry.get("type")
        try:
            if kind == "mount":
                _cleanup_mount(entry)
            elif kind == "loop":
                _cleanup_loop(entry)
            elif kind == "path":
                _cleanup_path(entry.get("path"))
        except Exception:
            continue


def _cleanup_process(entry: dict[str, Any]) -> None:
    pid = entry.get("pid")
    if not isinstance(pid, int):
        return
    try:
        os.kill(pid, 15)
    except OSError:
        return
    for _ in range(20):
        try:
            waited, _status = os.waitpid(pid, os.WNOHANG)
            if waited == pid:
                return
        except ChildProcessError:
            break
        except OSError:
            break
        time.sleep(0.05)
    try:
        os.kill(pid, 9)
    except OSError:
        return
    try:
        os.waitpid(pid, 0)
    except OSError:
        return


def _cleanup_mount(entry: dict[str, Any]) -> None:
    path = entry.get("path")
    if not path:
        return
    run(["umount", "-l", str(path)], check=False)


def _cleanup_lv(entry: dict[str, Any]) -> None:
    vg = entry.get("vg")
    name = entry.get("name")
    if vg and name:
        run(["lvremove", "-y", f"{vg}/{name}"], check=False)


def _cleanup_vg(entry: dict[str, Any]) -> None:
    name = entry.get("name")
    if name:
        run(["vgremove", "-y", str(name)], check=False)


def _cleanup_pv(entry: dict[str, Any]) -> None:
    device = entry.get("device")
    if device:
        run(["pvremove", "-y", str(device)], check=False)


def _cleanup_loop(entry: dict[str, Any]) -> None:
    from linux_practice_labs.util import loop_devices_for

    backing = entry.get("file")
    devices = []
    if backing:
        devices.extend(loop_devices_for(backing))
    device = entry.get("device")
    if device and device not in devices:
        # Only detach a named device when it still points at our backing file.
        if backing:
            current = loop_devices_for(backing)
            if device in current:
                devices.append(device)
        else:
            devices.append(device)
    for item in devices:
        run(["losetup", "-d", item], check=False)


def _cleanup_netns(entry: dict[str, Any]) -> None:
    name = entry.get("name")
    if name:
        run(["ip", "netns", "del", str(name)], check=False)


def _cleanup_user(entry: dict[str, Any]) -> None:
    name = entry.get("name")
    if not name or not user_exists(str(name)):
        return
    # Only remove accounts this lab created. The name was checked before creation.
    run(["userdel", "-r", str(name)], check=False)
    if user_exists(str(name)):
        run(["userdel", str(name)], check=False)
    # Ubuntu creates a private group with the same name as the user.
    if group_exists(str(name)):
        run(["groupdel", str(name)], check=False)


def _cleanup_group(entry: dict[str, Any]) -> None:
    name = entry.get("name")
    if name and group_exists(str(name)):
        run(["groupdel", str(name)], check=False)


def _cleanup_path(path: Any) -> None:
    if not path:
        return
    target = Path(path)
    if not target.exists() and not target.is_symlink():
        return
    if target.is_dir() and not target.is_symlink():
        run(["rm", "-rf", "--one-file-system", str(target)], check=False)
    else:
        try:
            target.unlink()
        except OSError:
            run(["rm", "-f", str(target)], check=False)
