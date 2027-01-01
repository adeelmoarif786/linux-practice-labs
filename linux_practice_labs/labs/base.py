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
    kind: str = "lab"
    difficulty: str = "beginner"
    requires_servers: list[str] = []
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
            elif kind == "process_tag":
                _cleanup_process_tag(entry)
            elif kind == "systemd_unit":
                _cleanup_systemd_unit(entry)
            elif kind == "apt_package":
                _cleanup_apt_package(entry)
            elif kind == "apt_source":
                _cleanup_apt_source(entry)
            elif kind == "crontab":
                _cleanup_crontab(entry)
            elif kind == "at_marker":
                _cleanup_at_marker(entry)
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


def _user_has_processes(uid: int) -> bool:
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            lines = (proc / "status").read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        info = {}
        for line in lines:
            key, _, value = line.partition(":")
            if key in ("State", "Uid"):
                info[key] = value.split()
        if info.get("State", [""])[0] in ("Z", "X"):
            continue
        # pkill -u matches the effective user ID.
        uids = info.get("Uid", [])
        if len(uids) >= 2 and int(uids[1]) == uid:
            return True
    return False


def _cleanup_user(entry: dict[str, Any]) -> None:
    name = entry.get("name")
    if not name or not user_exists(str(name)):
        return
    # Only remove accounts this lab created. The name was checked before creation.
    # A student shell or a cron job still running as a lab user prevents userdel.
    home = None
    uid = None
    if str(name).startswith("lpl"):
        account = pwd.getpwnam(str(name))
        uid = account.pw_uid
        if uid >= 1000 and uid != 65534:
            for _ in range(20):
                if not _user_has_processes(uid):
                    break
                run(["pkill", "-KILL", "-u", str(uid)], check=False)
                time.sleep(0.1)
    if (
        str(name).startswith(("lplcron-", "lplacct-", "lplold-", "lplexp-"))
        and uid is not None
        and uid >= 1000
        and uid != 65534
    ):
        account = pwd.getpwnam(str(name))
        if account.pw_dir == f"/home/{name}":
            home = Path(account.pw_dir)
    run(["userdel", "-r", str(name)], check=False)
    if user_exists(str(name)):
        run(["userdel", str(name)], check=False)
    if home is not None and not user_exists(str(name)):
        try:
            info = home.lstat()
        except FileNotFoundError:
            info = None
        if info is not None and (home.is_symlink() or info.st_uid == uid):
            _cleanup_path(home)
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


APT_LOCK_WAIT = 600


def _cleanup_run(args: list[str], timeout: int = 60):
    """Run a cleanup command; a timeout or missing command must not abort cleanup."""
    from linux_practice_labs.util import CommandError

    try:
        return run(args, check=False, timeout=timeout)
    except CommandError:
        return None


def _cleanup_process_tag(entry: dict[str, Any]) -> None:
    tag = entry.get("tag")
    if not tag or not isinstance(tag, str):
        return
    my_pid = os.getpid()
    matched: list[int] = []
    for proc_dir in Path("/proc").iterdir():
        if not proc_dir.name.isdigit():
            continue
        pid = int(proc_dir.name)
        if pid == my_pid:
            continue
        try:
            cmdline = (proc_dir / "cmdline").read_bytes().decode("utf-8", errors="replace")
        except OSError:
            continue
        if tag in cmdline:
            matched.append(pid)
    for pid in matched:
        try:
            os.kill(pid, 15)
        except OSError:
            pass
    if matched:
        time.sleep(0.2)
    for pid in matched:
        try:
            os.kill(pid, 9)
        except OSError:
            pass


def _cleanup_systemd_unit(entry: dict[str, Any]) -> None:
    name = entry.get("name")
    unit_dir = Path(entry.get("unit_dir") or "/etc/systemd/system")
    if not name or not isinstance(name, str) or not name.startswith("lpl-"):
        return
    for action in ("stop", "disable", "reset-failed"):
        _cleanup_run(["systemctl", action, name])
    _cleanup_path(unit_dir / name)
    _cleanup_path(unit_dir / f"{name}.d")
    for wants in unit_dir.glob("*.wants"):
        link = wants / name
        if link.is_symlink() or link.exists():
            _cleanup_path(link)
    _cleanup_run(["systemctl", "daemon-reload"])
    # Persistent timers record their last run here, and removing the unit leaves it behind.
    if name.endswith(".timer") and str(unit_dir) == "/etc/systemd/system":
        _cleanup_path(Path("/var/lib/systemd/timers") / f"stamp-{name}")


def _cleanup_apt_package(entry: dict[str, Any]) -> None:
    name = entry.get("name")
    if not name or not isinstance(name, str) or not name.startswith("lpl-"):
        return
    # unattended-upgrades or another apt run can hold the dpkg lock for minutes.
    # Wait for it instead of giving up and leaving the lab package installed.
    for _ in range(3):
        _cleanup_run(["apt-mark", "unhold", name])
        # apt-get waits for the dpkg lock (DPkg::Lock::Timeout); plain dpkg does not.
        _cleanup_run(
            [
                "apt-get",
                "-o",
                f"DPkg::Lock::Timeout={APT_LOCK_WAIT}",
                "-o",
                f"DPkg::Lock::Timeout::={APT_LOCK_WAIT}",
                "purge",
                "-y",
                name,
            ],
            timeout=APT_LOCK_WAIT + 60,
        )
        _cleanup_run(["dpkg", "--purge", "--force-all", name])
        status = _cleanup_run(["dpkg-query", "-W", "-f=${Status}", name])
        if status is None or status.returncode != 0:
            break
        time.sleep(2)


def _cleanup_apt_source(entry: dict[str, Any]) -> None:
    path = entry.get("path")
    if path:
        _cleanup_path(path)
    tag = entry.get("list_tag")
    if tag and isinstance(tag, str):
        lists_dir = Path("/var/lib/apt/lists")
        if lists_dir.is_dir():
            for item in lists_dir.iterdir():
                if tag in item.name and item.is_file():
                    _cleanup_path(item)


def _cleanup_crontab(entry: dict[str, Any]) -> None:
    user = entry.get("user")
    if not user or not isinstance(user, str) or not user.startswith("lpl"):
        return
    run(["crontab", "-r", "-u", user], check=False)


def _cleanup_at_marker(entry: dict[str, Any]) -> None:
    marker = entry.get("marker")
    if not marker or not isinstance(marker, str):
        return
    listed = run(["atq"], check=False)
    if listed.returncode != 0:
        return
    for line in listed.stdout.splitlines():
        parts = line.split()
        if not parts or not parts[0].isdigit():
            continue
        job_id = parts[0]
        body = run(["at", "-c", job_id], check=False)
        if body.returncode == 0 and marker in body.stdout:
            run(["atrm", job_id], check=False)
