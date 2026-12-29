"""Safety checks: disposable VM, root only when needed, tracked resources only."""

from __future__ import annotations

import os
import pwd
import sys
from pathlib import Path

from linux_practice_labs.util import run


OVERRIDE_FLAG = "--allow-non-vm"
OVERRIDE_ENV = "LINUX_PRACTICE_LABS_ALLOW_NON_VM"


class SafetyError(RuntimeError):
    """The lab refused to continue because a safety check failed."""


def detect_virtualization() -> str:
    """Return the virtualization type, or 'none' when this looks like bare metal."""
    completed = run(["systemd-detect-virt"], check=False)
    value = (completed.stdout or "").strip()
    if completed.returncode == 0 and value and value != "none":
        return value

    # systemd-detect-virt returns 1 and prints "none" on bare metal.
    dmi_vendor = _read_first(
        "/sys/class/dmi/id/sys_vendor",
        "/sys/class/dmi/id/product_name",
    )
    markers = (
        "virtualbox",
        "innotek",
        "kvm",
        "qemu",
        "vmware",
        "microsoft",
        "xen",
        "bochs",
        "parallels",
        "amazon",
        "google",
        "oracle",
    )
    haystack = dmi_vendor.lower()
    if any(marker in haystack for marker in markers):
        return dmi_vendor or "dmi"

    cpuinfo = _read_first("/proc/cpuinfo") or ""
    if "hypervisor" in cpuinfo.lower():
        return "hypervisor"

    return "none"


def require_virtual_machine(allow_non_vm: bool) -> str:
    virt = detect_virtualization()
    if virt != "none":
        return virt
    if allow_non_vm or os.environ.get(OVERRIDE_ENV) == "1":
        return "none"
    raise SafetyError(
        "This tool is meant for a disposable virtual machine.\n"
        "It looks like this system is not a VM, so the lab refused to start.\n"
        "If you really intend to run it here, repeat the command with "
        f"{OVERRIDE_FLAG}."
    )


def invoking_user() -> str:
    """Return the student account, even when the CLI was started with sudo."""
    sudo_user = os.environ.get("SUDO_USER")
    if sudo_user and sudo_user != "root":
        return sudo_user
    return pwd.getpwuid(os.getuid()).pw_name


def invoking_home(username: str) -> Path:
    try:
        return Path(pwd.getpwnam(username).pw_dir)
    except KeyError:
        return Path.home()


def require_root(reason: str) -> None:
    if os.geteuid() == 0:
        return
    raise SafetyError(
        "This command needs root privileges.\n"
        f"Why: {reason}\n"
        "Re-run it with sudo, for example:\n"
        f"  sudo {' '.join(sys.argv)}"
    )


def reexec_with_sudo(reason: str) -> None:
    """Ask for root, explain why, and restart this command under sudo."""
    if os.geteuid() == 0:
        return
    print("This command needs root privileges.")
    print(f"Why: {reason}")
    print("Asking sudo to continue...")
    launcher = os.environ.get("LINUX_PRACTICE_LABS_LAUNCHER")
    if launcher:
        os.execvp("sudo", ["sudo", "--", launcher, *sys.argv[1:]])
    os.execvp("sudo", ["sudo", "--", sys.executable, "-m", "linux_practice_labs", *sys.argv[1:]])


def _read_first(*paths: str) -> str:
    for path in paths:
        try:
            text = Path(path).read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            continue
        if text:
            return text
    return ""
