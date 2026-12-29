"""Lab: permissions, special bits, and ACLs."""

from __future__ import annotations

import os
import random
from pathlib import Path

from linux_practice_labs.labs.base import (
    Lab,
    LabContext,
    Task,
    Grade,
    token,
    ensure_absent_user,
    ensure_absent_group,
    chown_student,
    student_owner,
)
from linux_practice_labs.util import run, file_mode, owner_names, read_text


class PermissionsLab(Lab):
    id = "permissions"
    title = "Permissions, special bits, and ACLs"
    topic = "permissions"
    difficulty = "intermediate"
    summary = "Set modes, SGID, the sticky bit, and an ACL, then repair access."
    skills = ["chmod", "sgid", "sticky", "acl", "break-fix"]
    distro_notes = (
        "Ubuntu stores POSIX ACLs with the acl package and shows them with getfacl. "
        "The same ACL commands exist on many other distributions, but some minimal "
        "images do not install the acl package by default."
    )
    scenario = (
        "A project directory was copied with loose permissions. Shared folders, a "
        "drop directory, and a private plan all need the right access."
    )
    root_reason = (
        "The lab creates temporary accounts and files, then grades ownership and ACLs. "
        "It removes only the accounts and directories it created."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "group": f"lpl{mark}dev",
            "writer": f"lpl{mark}devu",
            "reader": f"lpl{mark}read",
        }

    def setup(self, ctx: LabContext) -> None:
        ensure_absent_group(ctx.var("group"))
        ensure_absent_user(ctx.var("writer"))
        ensure_absent_user(ctx.var("reader"))

        run(["groupadd", ctx.var("group")])
        ctx.track("group", name=ctx.var("group"))
        run(["useradd", "--create-home", "--shell", "/bin/bash", ctx.var("writer")])
        ctx.track("user", name=ctx.var("writer"))
        run(["useradd", "--create-home", "--shell", "/bin/bash", ctx.var("reader")])
        ctx.track("user", name=ctx.var("reader"))
        run(["usermod", "-aG", ctx.var("group"), ctx.var("writer")])

        work = ctx.workdir
        docs = work / "docs"
        docs.mkdir()
        report = docs / "report.txt"
        report.write_text(self.data_text("docs/report.txt", token=ctx.var("token")), encoding="utf-8")
        os.chmod(report, 0o666)

        shared = work / "shared"
        shared.mkdir()
        os.chmod(shared, 0o755)

        team = work / "teamdrop"
        team.mkdir()
        os.chmod(team, 0o770)

        scratch = work / "scratch"
        scratch.mkdir()
        os.chmod(scratch, 0o777)

        secret = work / "secret"
        secret.mkdir()
        plan = secret / "plan.txt"
        plan.write_text(self.data_text("secret/plan.txt", token=ctx.var("token")), encoding="utf-8")
        os.chmod(secret, 0o750)
        os.chmod(plan, 0o640)

        vault = work / "vault"
        vault.mkdir()
        data = vault / "data.txt"
        data.write_text(self.data_text("vault/data.txt", token=ctx.var("token")), encoding="utf-8")
        os.chmod(data, 0o644)
        # Break-and-fix: the directory is not searchable, so data.txt cannot be read.
        os.chmod(vault, 0o600)

        chown_student(work, ctx.student)
        # Keep the secret readable by the student owner; the ACL task adds the reader.
        run(["chown", student_owner(ctx.student), str(secret), str(plan)])

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        writer = ctx.var("writer")
        reader = ctx.var("reader")
        group = ctx.var("group")
        return [
            Task(
                1,
                "Tighten the report file",
                (
                    f"Set {work}/docs/report.txt so it is owned by {writer} and group {group}, "
                    "with mode 640."
                ),
                ["chmod"],
                "Practice setting owner, group, and a precise file mode.",
                [
                    "chown can set the owner and group together.",
                    "Mode 640 means the owner can read and write, the group can read, and others have no access.",
                    "Check the result with ls -l.",
                ],
            ),
            Task(
                2,
                "Open the shared directory to the group",
                f"Set {work}/shared to group {group} and mode 770.",
                ["chmod"],
                "Practice giving a group full access to a directory.",
                [
                    "The owner can stay the current owner.",
                    "Mode 770 gives the owner and group read, write, and execute.",
                    "Others should have no access.",
                ],
            ),
            Task(
                3,
                "Keep new team files in the group",
                (
                    f"Set the setgid bit on {work}/teamdrop so new files inherit group {group}. "
                    f"The directory group must be {group}, and the mode must be 2770."
                ),
                ["sgid"],
                "Practice using the setgid bit on a shared directory.",
                [
                    "New files in a setgid directory inherit the directory's group.",
                    "The numeric mode for setgid plus 770 is 2770.",
                    "Set both the group and the mode.",
                ],
            ),
            Task(
                4,
                "Protect the scratch directory",
                (
                    f"Set the sticky bit on {work}/scratch and leave it writable by everyone. "
                    "The mode must be 1777."
                ),
                ["sticky"],
                "Practice using the sticky bit on a world-writable directory.",
                [
                    "The sticky bit stops users from deleting files they do not own.",
                    "World-writable plus sticky is mode 1777.",
                    "chmod can set that mode directly.",
                ],
            ),
            Task(
                5,
                "Grant one reader with an ACL",
                (
                    f"Give user {reader} read permission on {work}/secret/plan.txt with an ACL. "
                    "Do not make the file world-readable."
                ),
                ["acl"],
                "Practice granting one extra user access without changing the basic mode for everyone.",
                [
                    "An ACL can add a named user without opening the file to others.",
                    "setfacl changes ACLs; getfacl shows them.",
                    f"The named user is {reader}, and the permission is read.",
                ],
            ),
            Task(
                6,
                "Repair the vault directory",
                (
                    f"{work}/vault/data.txt cannot be read because the vault directory permissions "
                    "are wrong. Make the directory searchable and readable by its owner so the file "
                    "can be read again. Do not change the contents of data.txt."
                ),
                ["break-fix", "chmod"],
                "Practice noticing that a file can be unreadable because its directory lacks execute permission.",
                [
                    "A directory needs execute permission before files inside it can be opened.",
                    "Check the directory mode, not only the file mode.",
                    "Restore owner read and execute permission on the vault directory.",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        writer = ctx.var("writer")
        reader = ctx.var("reader")
        group = ctx.var("group")

        if number == 1:
            path = work / "docs" / "report.txt"
            if owner_names(path) != (writer, group):
                return Grade(False, "docs/report.txt does not have the requested owner and group.")
            if file_mode(path) != 0o640:
                return Grade(False, "docs/report.txt does not have mode 640.")
            return Grade(True, "The report file has the requested owner, group, and mode.")

        if number == 2:
            path = work / "shared"
            owners = owner_names(path)
            if owners is None or owners[1] != group:
                return Grade(False, "shared is not in the requested group.")
            if file_mode(path) != 0o770:
                return Grade(False, "shared does not have mode 770.")
            return Grade(True, "The shared directory is open to the group.")

        if number == 3:
            path = work / "teamdrop"
            owners = owner_names(path)
            if owners is None or owners[1] != group:
                return Grade(False, "teamdrop is not in the requested group.")
            if file_mode(path) != 0o2770:
                return Grade(False, "teamdrop does not have mode 2770.")
            return Grade(True, "teamdrop has the setgid bit and the requested group.")

        if number == 4:
            path = work / "scratch"
            if file_mode(path) != 0o1777:
                return Grade(False, "scratch does not have mode 1777.")
            return Grade(True, "scratch has the sticky bit and remains world-writable.")

        if number == 5:
            path = work / "secret" / "plan.txt"
            mode = file_mode(path)
            if mode is None:
                return Grade(False, "secret/plan.txt is missing.")
            if mode & 0o004:
                return Grade(False, "secret/plan.txt is world-readable. The extra access should come from an ACL.")
            acl = run(["getfacl", "-p", str(path)], check=False)
            if acl.returncode != 0:
                return Grade(False, "Could not read the ACL on secret/plan.txt.")
            needle = f"user:{reader}:r"
            if needle not in acl.stdout and f"user:{reader}:r--" not in acl.stdout:
                return Grade(False, f"secret/plan.txt does not grant read access to {reader} through an ACL.")
            return Grade(True, f"{reader} can read the plan through an ACL.")

        if number == 6:
            vault = work / "vault"
            data = vault / "data.txt"
            mode = file_mode(vault)
            if mode is None or (mode & 0o500) != 0o500:
                return Grade(False, "vault is still missing owner read or execute permission.")
            expected = f"vault {ctx.var('token')}\n"
            if read_text(data) != expected:
                return Grade(False, "vault/data.txt contents were changed.")
            # Confirm the file can actually be opened now.
            try:
                data.read_text(encoding="utf-8")
            except OSError:
                return Grade(False, "vault/data.txt still cannot be read.")
            return Grade(True, "The vault directory is searchable again and the data file is unchanged.")

        return Grade(False, "Unknown task.")
