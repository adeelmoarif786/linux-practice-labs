"""Lab: partitions, LVM, filesystems, and mounts on a loop device."""

from __future__ import annotations

import os
import random
import re
import shutil
from pathlib import Path

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student
from linux_practice_labs.util import (
    run,
    loop_devices_for,
    is_mountpoint,
    mount_fstype,
    mount_source,
)


IMAGE_MIB = 160
INITIAL_LV_MIB = 48
GROWN_LV_MIB = 80


class StorageLab(Lab):
    id = "storage"
    title = "Storage, LVM, and mounts"
    topic = "storage"
    difficulty = "intermediate"
    summary = "Partition a loop disk, build LVM storage, mount it, and grow the volume."
    skills = ["partitions", "lvm", "filesystems", "mount", "break-fix"]
    distro_notes = (
        "Ubuntu uses LVM2, ext4, and the loop driver from the stock kernel. "
        "The same tools exist on other distributions, but device names and the "
        "packages that provide fdisk or parted can differ."
    )
    scenario = (
        "A spare file-backed disk is available for a small data volume. The VM's "
        "real disks must stay untouched."
    )
    root_reason = (
        "Loop devices, LVM, and mounts require root. The lab uses a file-backed "
        "disk and removes only the volume group, loop device, and files it created."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "vg": f"lplvg{mark}",
            "lv": "data",
            "image_mib": IMAGE_MIB,
            "initial_lv_mib": INITIAL_LV_MIB,
            "grown_lv_mib": GROWN_LV_MIB,
        }

    def setup(self, ctx: LabContext) -> None:
        _require_storage_tools()
        vg = ctx.var("vg")
        existing = run(["vgs", "--noheadings", "-o", "vg_name"], check=False)
        if vg in existing.stdout.split():
            raise RuntimeError(
                f"Volume group {vg} already exists. The lab will not reuse it."
            )

        image = ctx.workdir / "disk.img"
        run(["truncate", "-s", f"{IMAGE_MIB}M", str(image)])
        ctx.track("path", path=str(image))
        ctx.variables["image"] = str(image)
        ctx.variables["storage_boot_id"] = _boot_id()
        ctx.variables["storage_attached"] = False

        mount_data = ctx.workdir / "mnt" / "data"
        mount_rescue = ctx.workdir / "mnt" / "rescue"
        mount_data.mkdir(parents=True)
        mount_rescue.mkdir(parents=True)
        ctx.track("mount", path=str(mount_data))
        ctx.track("mount", path=str(mount_rescue))
        ctx.track("vg", name=vg)
        ctx.track("lv", vg=vg, name="data")
        ctx.track("lv", vg=vg, name="rescue")

        shutil.copyfile(self.data_dir / "README.txt", ctx.workdir / "README.txt")
        chown_student(ctx.workdir, ctx.student)
        # Mount points must stay usable by root during grading and cleanup.
        run(["chown", "root:root", str(ctx.workdir / "mnt"), str(mount_data), str(mount_rescue)])

    def restore(self, ctx: LabContext) -> None:
        image = ctx.variables.get("image")
        if not image or not Path(image).exists():
            return
        devices = loop_devices_for(image)
        boot = _boot_id()
        previous = ctx.variables.get("storage_boot_id")
        if devices:
            ctx.variables["storage_attached"] = True
        elif previous and boot and previous != boot:
            # Only a reboot removes the loop mapping expected by the lab.
            # Before the student attaches the disk, leave it unattached.
            if ctx.variables.get("storage_attached") or _image_has_data(image):
                completed = run(["losetup", "--find", "--show", "-P", image], check=False)
                if completed.returncode == 0:
                    device = completed.stdout.strip()
                    ctx.track("loop", device=device, file=image)
        if boot:
            ctx.variables["storage_boot_id"] = boot
        # If the student had mounted the volumes, leave remounting to them unless
        # the mount is still recorded and the device is back. Grading checks current state.

    def tasks(self, ctx: LabContext) -> list[Task]:
        image = ctx.var("image")
        vg = ctx.var("vg")
        data_mnt = ctx.workdir / "mnt" / "data"
        rescue_mnt = ctx.workdir / "mnt" / "rescue"
        return [
            Task(
                1,
                "Attach the lab disk",
                (
                    f"Attach {image} as a loop device so the kernel sees it as a disk. "
                    "Do not use the VM's real disks."
                ),
                ["partitions"],
                "Practice attaching a file-backed disk with losetup.",
                [
                    "losetup can connect a file to a free loop device.",
                    "The -P option asks the kernel to scan partitions.",
                    "losetup -a lists current loop devices.",
                ],
            ),
            Task(
                2,
                "Create a partition",
                (
                    f"Create a GPT partition table on the loop disk for {image} and add one "
                    "Linux partition that uses most of the disk."
                ),
                ["partitions"],
                "Practice creating a GPT label and a partition on a spare disk.",
                [
                    "Work on the loop device, not on /dev/sda or the VM root disk.",
                    "parted or fdisk can create a GPT label and a partition.",
                    "After partitioning, the loop device should show a partition such as p1.",
                ],
            ),
            Task(
                3,
                "Create the LVM volume",
                (
                    f"Create an LVM physical volume on that partition, a volume group named {vg}, "
                    f"and a logical volume named data with size {INITIAL_LV_MIB} MiB."
                ),
                ["lvm"],
                "Practice the PV, VG, and LV steps in order.",
                [
                    "pvcreate prepares the partition.",
                    "vgcreate creates the volume group.",
                    "lvcreate creates the logical volume.",
                ],
            ),
            Task(
                4,
                "Format and mount the volume",
                (
                    f"Create an ext4 filesystem on /dev/{vg}/data and mount it at {data_mnt}."
                ),
                ["filesystems", "mount"],
                "Practice mkfs and a temporary mount.",
                [
                    "mkfs.ext4 creates the filesystem.",
                    "The mount point already exists.",
                    "findmnt or df can confirm the mount.",
                ],
            ),
            Task(
                5,
                "Grow the volume",
                (
                    f"Grow the data logical volume to at least {GROWN_LV_MIB} MiB and grow the "
                    "ext4 filesystem so the mounted directory can use the new space."
                ),
                ["lvm", "filesystems"],
                "Practice extending a logical volume and then the filesystem.",
                [
                    "Growing the logical volume does not by itself grow ext4.",
                    "lvextend can add space.",
                    "resize2fs grows an ext4 filesystem.",
                ],
            ),
            Task(
                6,
                "Mount the rescue volume",
                (
                    f"Create a second logical volume named rescue in {vg}, size 24 MiB, "
                    f"format it ext4, and mount it at {rescue_mnt}. "
                    "This is the break-and-fix task: the rescue mount point is empty until "
                    "that volume is available and mounted."
                ),
                ["break-fix", "lvm", "mount"],
                "Practice bringing a missing filesystem online and mounting it where it is needed.",
                [
                    "The rescue mount point exists but nothing is mounted there yet.",
                    "Create the logical volume in the same volume group.",
                    "Format it and mount it at the rescue path.",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        image = str(ctx.var("image"))
        vg = str(ctx.var("vg"))
        devices = loop_devices_for(image)

        if number == 1:
            if not devices:
                return Grade(False, "The lab disk image is not attached to a loop device.")
            return Grade(True, "The lab disk image is attached to a loop device.")

        if number == 2:
            partition = _partition_device(devices)
            if partition is None:
                return Grade(False, "No partition was found on the lab loop disk.")
            return Grade(True, "The lab loop disk has a partition.")

        if number == 3:
            if not _lv_exists(vg, "data"):
                return Grade(False, f"Logical volume {vg}/data is missing.")
            size = _lv_size_mib(vg, "data")
            if size is None or size + 1 < INITIAL_LV_MIB:
                return Grade(False, f"Logical volume {vg}/data is smaller than {INITIAL_LV_MIB} MiB.")
            return Grade(True, "The data logical volume exists.")

        if number == 4:
            mount = ctx.workdir / "mnt" / "data"
            if not is_mountpoint(mount):
                return Grade(False, "mnt/data is not a mount point.")
            if mount_fstype(mount) != "ext4":
                return Grade(False, "mnt/data is not mounted as ext4.")
            source = mount_source(mount) or ""
            if vg not in source and "mapper" not in source:
                return Grade(False, "mnt/data is not mounted from the lab logical volume.")
            return Grade(True, "The data volume is formatted and mounted.")

        if number == 5:
            size = _lv_size_mib(vg, "data")
            if size is None or size + 1 < GROWN_LV_MIB:
                return Grade(False, f"Logical volume {vg}/data is smaller than {GROWN_LV_MIB} MiB.")
            mount = ctx.workdir / "mnt" / "data"
            if not is_mountpoint(mount):
                return Grade(False, "mnt/data is not mounted, so the grown filesystem cannot be checked.")
            fs_mib = _filesystem_size_mib(mount)
            if fs_mib is None or fs_mib + 2 < GROWN_LV_MIB:
                return Grade(False, "The ext4 filesystem was not grown to match the larger logical volume.")
            return Grade(True, "The data volume and filesystem were grown.")

        if number == 6:
            if not _lv_exists(vg, "rescue"):
                return Grade(False, f"Logical volume {vg}/rescue is missing.")
            mount = ctx.workdir / "mnt" / "rescue"
            if not is_mountpoint(mount):
                return Grade(False, "mnt/rescue is not mounted.")
            if mount_fstype(mount) != "ext4":
                return Grade(False, "mnt/rescue is not mounted as ext4.")
            return Grade(True, "The rescue volume is formatted and mounted.")

        return Grade(False, "Unknown task.")

    def cleanup(self, ctx: LabContext) -> None:
        # Unmount first, then remove LVM objects that belong to this lab's volume group.
        for entry in ctx.resources:
            if entry.get("type") == "mount" and entry.get("path"):
                run(["umount", "-l", str(entry["path"])], check=False)
        vg = str(ctx.variables.get("vg", ""))
        if vg and vg.startswith("lplvg"):
            run(["lvremove", "-y", vg], check=False)
            run(["vgremove", "-y", vg], check=False)
        image = ctx.variables.get("image")
        if image:
            for device in loop_devices_for(image):
                # Wipe LVM labels only on this lab's loop partitions.
                run(["pvremove", "-y", f"{device}p1"], check=False)
                run(["pvremove", "-y", device], check=False)
                run(["losetup", "-d", device], check=False)
        super().cleanup(ctx)
        # LVM keeps metadata archives after the volume group itself is removed.
        owned = any(e.get("type") == "vg" and e.get("name") == vg for e in ctx.resources)
        if owned and re.fullmatch(r"lplvg[a-z0-9]+", vg):
            archive = Path("/etc/lvm/archive")
            pattern = re.compile(re.escape(vg) + r"_[0-9]+-[0-9]+\.vg")
            if archive.is_dir() and not archive.is_symlink():
                for path in archive.iterdir():
                    if pattern.fullmatch(path.name) and (path.is_file() or path.is_symlink()):
                        path.unlink(missing_ok=True)
            backup = Path("/etc/lvm/backup") / vg
            if backup.is_file() or backup.is_symlink():
                backup.unlink(missing_ok=True)


def _boot_id() -> str:
    try:
        return Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii").strip()
    except OSError:
        return ""


def _image_has_data(image: str) -> bool:
    # The student may attach and partition the disk, then reboot before any lab command.
    try:
        with open(image, "rb") as handle:
            return any(handle.read(4096))
    except OSError:
        return False


def _require_storage_tools() -> None:
    missing = [name for name in ("losetup", "pvcreate", "vgcreate", "lvcreate", "mkfs.ext4") if not _which(name)]
    if missing:
        raise RuntimeError(
            "This lab needs storage tools that are not installed: " + ", ".join(missing)
        )
    probe = run(["dmsetup", "version"], check=False)
    if probe.returncode != 0:
        raise RuntimeError(
            "LVM cannot talk to the kernel device-mapper driver on this system. "
            "Use a normal Ubuntu Server virtual machine."
        )


def _which(name: str) -> bool:
    search = os.environ.get("PATH", "").split(":") + ["/usr/sbin", "/sbin", "/usr/bin", "/bin"]
    for directory in search:
        if directory and (Path(directory) / name).exists():
            return True
    return False


def _partition_device(devices: list[str]) -> str | None:
    for device in devices:
        candidate = f"{device}p1"
        if Path(candidate).exists():
            return candidate
        completed = run(["lsblk", "-ln", "-o", "NAME,TYPE", device], check=False)
        for line in completed.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "part":
                return f"/dev/{parts[0]}"
    return None


def _lv_exists(vg: str, name: str) -> bool:
    completed = run(["lvs", "--noheadings", "-o", "lv_name", vg], check=False)
    return name in completed.stdout.split()


def _lv_size_mib(vg: str, name: str) -> float | None:
    completed = run(
        ["lvs", "--noheadings", "--units", "m", "--nosuffix", "-o", "lv_size", f"{vg}/{name}"],
        check=False,
    )
    text = completed.stdout.strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _filesystem_size_mib(mount: Path) -> float | None:
    # df reports usable space and excludes ext4 metadata. The superblock records
    # the actual filesystem size, independent of that metadata overhead.
    source = mount_source(mount)
    if not source:
        return None
    completed = run(["env", "LC_ALL=C", "dumpe2fs", "-h", source], check=False)
    if completed.returncode != 0:
        return None
    values: dict[str, str] = {}
    for line in completed.stdout.splitlines():
        key, separator, value = line.partition(":")
        if separator and key in ("Block count", "Block size"):
            values[key] = value.strip()
    try:
        return int(values["Block count"]) * int(values["Block size"]) / (1024 * 1024)
    except (KeyError, ValueError):
        return None
