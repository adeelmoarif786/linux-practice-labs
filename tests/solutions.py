"""Reference solutions used by the automated tests.

These functions act on the live lab state. They are not shown to students.
"""

from __future__ import annotations

import os
import tarfile
from pathlib import Path

from linux_practice_labs import state
from linux_practice_labs.util import run, loop_devices_for


def current() -> dict:
    payload = state.load_current()
    if not payload:
        raise RuntimeError("no active lab")
    return payload


def solve_files(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    variables = cur["variables"]
    ledger = next((work / "inbox").rglob(variables["ledger_name"]))
    answers = work / "answers"
    answers.mkdir(exist_ok=True)
    (answers / "ledger.csv").write_text(ledger.read_text(encoding="utf-8"), encoding="utf-8")
    if partial:
        return

    size_kib = int(variables["size_kib"])
    lines = []
    for path in (work / "varlog").rglob("*.log"):
        if path.stat().st_size > size_kib * 1024:
            lines.append(str(path.relative_to(work / "varlog")))
    (answers / "large-logs.txt").write_text("\n".join(sorted(lines)) + "\n", encoding="utf-8")

    os.link(answers / "ledger.csv", answers / "hardlink-ledger.csv")
    os.symlink("ledger.csv", answers / "ledger-link")

    matches = []
    needle = variables["error_token"]
    for path in (work / "logs").rglob("*"):
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                if needle in line:
                    matches.append(line)
    (answers / "errors.txt").write_text("\n".join(matches) + "\n", encoding="utf-8")

    with tarfile.open(answers / "backup.tar.gz", "w:gz") as tar:
        tar.add(work / "project", arcname="project")

    good = (work / "app" / "config.ini.good").read_text(encoding="utf-8")
    config = work / "app" / "config.ini"
    config.unlink()
    config.write_text(good, encoding="utf-8")


def solve_users(partial: bool = False) -> None:
    cur = current()
    variables = cur["variables"]
    group = variables["group"]
    operator = variables["operator"]
    helper = variables["helper"]
    departed = variables["departed"]
    run(["groupadd", group])
    if partial:
        return
    run(
        [
            "useradd",
            "--create-home",
            "--shell",
            "/bin/bash",
            "--comment",
            "Lab operator",
            operator,
        ]
    )
    run(["usermod", "-aG", group, operator])
    run(["passwd", "-l", departed])
    shared = Path(cur["workdir"]) / "shared"
    run(["chown", f"{operator}:{group}", str(shared)])
    run(["chmod", "2770", str(shared)])
    run(["usermod", "--shell", "/bin/bash", helper])
    run(["usermod", "-aG", group, helper])


def solve_permissions(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    variables = cur["variables"]
    report = work / "docs" / "report.txt"
    run(["chown", f"{variables['writer']}:{variables['group']}", str(report)])
    run(["chmod", "640", str(report)])
    if partial:
        return
    run(["chgrp", variables["group"], str(work / "shared")])
    run(["chmod", "770", str(work / "shared")])
    run(["chgrp", variables["group"], str(work / "teamdrop")])
    run(["chmod", "2770", str(work / "teamdrop")])
    run(["chmod", "1777", str(work / "scratch")])
    run(["setfacl", "-m", f"u:{variables['reader']}:r", str(work / "secret" / "plan.txt")])
    run(["chmod", "700", str(work / "vault")])


def solve_sudo(partial: bool = False) -> None:
    cur = current()
    variables = cur["variables"]
    user = variables["user"]
    status = variables["status_cmd"]
    restart = variables["restart_cmd"]
    sudoers = Path(variables["sudoers"])
    draft = Path(cur["workdir"]) / "draft-sudoers"
    if partial:
        # Complete only the first task: allow the status command, nothing else.
        content = f"{user} ALL=(root) {status}\n"
        sudoers.write_text(content, encoding="utf-8")
        os.chmod(sudoers, 0o440)
        os.chown(sudoers, 0, 0)
        return
    content = (
        f"{user} ALL=(root) {status}\n"
        f"{user} ALL=(root) NOPASSWD: {restart}\n"
    )
    draft.write_text(content, encoding="utf-8")
    checked = run(["visudo", "-cf", str(draft)], check=False)
    if checked.returncode != 0:
        raise RuntimeError(checked.stderr)
    sudoers.write_text(content, encoding="utf-8")
    os.chmod(sudoers, 0o440)
    os.chown(sudoers, 0, 0)


def solve_storage(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    variables = cur["variables"]
    image = variables["image"]
    vg = variables["vg"]
    attached = run(["losetup", "--find", "--show", "-P", image])
    device = attached.stdout.strip()
    run(["parted", "-s", device, "mklabel", "gpt", "mkpart", "primary", "1MiB", "100%"])
    run(["partprobe", device], check=False)
    partition = f"{device}p1"
    for _ in range(20):
        if Path(partition).exists():
            break
        run(["sleep", "0.2"])
    if partial:
        return
    run(["pvcreate", "-ff", "-y", partition])
    run(["vgcreate", vg, partition])
    run(["lvcreate", "-y", "-n", "data", "-L", f"{variables['initial_lv_mib']}M", vg])
    run(["mkfs.ext4", "-q", f"/dev/{vg}/data"])
    run(["mount", f"/dev/{vg}/data", str(work / "mnt" / "data")])
    run(["lvextend", "-L", f"{variables['grown_lv_mib']}M", f"/dev/{vg}/data"])
    run(["resize2fs", f"/dev/{vg}/data"])
    run(["lvcreate", "-y", "-n", "rescue", "-L", "24M", vg])
    run(["mkfs.ext4", "-q", f"/dev/{vg}/rescue"])
    run(["mount", f"/dev/{vg}/rescue", str(work / "mnt" / "rescue")])


def solve_networking(partial: bool = False) -> None:
    cur = current()
    variables = cur["variables"]
    nsa = variables["nsa"]
    nsb = variables["nsb"]
    prefix = variables["prefix"]
    run(["ip", "netns", "exec", nsa, "ip", "addr", "add", f"{variables['ipa']}/{prefix}", "dev", variables["ifa"]])
    run(["ip", "netns", "exec", nsb, "ip", "addr", "add", f"{variables['ipb']}/{prefix}", "dev", variables["ifb"]])
    for ns, iface in ((nsa, variables["ifa"]), (nsb, variables["ifb"]), (nsa, "lo"), (nsb, "lo")):
        run(["ip", "netns", "exec", ns, "ip", "link", "set", iface, "up"])
    if partial:
        return
    run(["ip", "netns", "exec", nsb, "ip", "addr", "add", f"{variables['extra_ip']}/32", "dev", "lo"])
    run(["ip", "netns", "exec", nsa, "ip", "route", "add", variables["extra_net"], "via", variables["ipb"]])
    answers = Path(cur["workdir"]) / "answers"
    answers.mkdir(exist_ok=True)
    (answers / "port.txt").write_text(f"{variables['port']}\n", encoding="utf-8")
    hosts = Path("/etc/netns") / nsa / "hosts"
    hosts.write_text(
        f"127.0.0.1 localhost\n{variables['ipb']} {variables['hostname']}\n",
        encoding="utf-8",
    )


SOLVERS = {
    "files": solve_files,
    "users": solve_users,
    "permissions": solve_permissions,
    "sudo": solve_sudo,
    "storage": solve_storage,
    "networking": solve_networking,
}
