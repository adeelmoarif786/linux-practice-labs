"""Chapter 2 Guided Exercise: Making Links Between Files."""

from __future__ import annotations

import os
import pwd
import random
from pathlib import Path
from typing import Any

from linux_practice_labs.labs.base import Grade, Lab, LabContext, Task, chown_student, token


class Ch02LinksGuidedLab(Lab):
    id = "ch02-links"
    kind = "guided"
    title = "Guided Exercise: Making Links Between Files"
    topic = "ch02-links"
    difficulty = "beginner"
    summary = "Create a hard link and a relative symbolic link, inspect them, and repair a broken symbolic link."
    skills = [
        "hard links (ln, ls -li)",
        "symbolic links (ln -s, readlink)",
        "repairing a broken symbolic link",
    ]
    distro_notes = "ln, ls -li, and readlink behave the same on Ubuntu, Debian, RHEL, Fedora, SUSE, and Arch."
    scenario = (
        "Follow the Chapter 2 guided exercise 'Making Links Between Files' in your study notes. "
        "The steps use the files in this workspace."
    )

    def make_variables(self, rng: random.Random) -> dict[str, Any]:
        return {"token": token(rng, 4)}

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        mark = ctx.var("token")
        (work / "README.txt").write_text(self.data_text("README.txt", workdir=work), encoding="utf-8")

        originals = work / "originals"
        originals.mkdir()
        (originals / "report.txt").write_text(f"report {mark}\n", encoding="utf-8")
        (work / "links").mkdir()

        app = work / "app"
        app.mkdir()
        (app / "settings.ini.good").write_text(f"mode=live\nrun={mark}\n", encoding="utf-8")
        os.symlink("missing-settings.ini", app / "settings.ini")

        chown_student(work, ctx.student)

        home = Path(pwd.getpwnam(ctx.student).pw_dir)
        link = home / "ch02-links"
        if not link.exists() and not link.is_symlink():
            link.symlink_to(work)
            info = pwd.getpwnam(ctx.student)
            try:
                os.lchown(link, info.pw_uid, info.pw_gid)
            except OSError:
                pass
            ctx.track("path", path=str(link))

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        return [
            Task(
                number=1,
                title="Create a hard link",
                prompt=(
                    f"Create a hard link at {work}/links/report-hard.txt that points to "
                    f"{work}/originals/report.txt."
                ),
                skills=["hard links (ln, ls -li)"],
                practice="Practise ln and check with ls -li that both names share one inode.",
                hints=[
                    "ln ORIGINAL LINK creates a hard link.",
                    "Run: ln originals/report.txt links/report-hard.txt",
                ],
            ),
            Task(
                number=2,
                title="Create a relative symbolic link",
                prompt=(
                    f"Create a symbolic link at {work}/links/report-soft.txt whose target is the "
                    "relative path ../originals/report.txt."
                ),
                skills=["symbolic links (ln -s, readlink)"],
                practice="Practise ln -s with a relative target, and check it with readlink.",
                hints=[
                    "ln -s TARGET LINK creates a symbolic link. The target is read from the link's own directory.",
                    "Run: ln -s ../originals/report.txt links/report-soft.txt",
                ],
            ),
            Task(
                number=3,
                title="Repair a broken symbolic link",
                prompt=(
                    f"{work}/app/settings.ini is a broken symbolic link. Replace it with a regular file "
                    f"whose contents match {work}/app/settings.ini.good."
                ),
                skills=["repairing a broken symbolic link"],
                practice="Remove the broken link first, then copy the good file into its place.",
                hints=[
                    "Copying onto a symbolic link writes through it. Remove the link first.",
                    "Run: rm app/settings.ini && cp app/settings.ini.good app/settings.ini",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        original = work / "originals" / "report.txt"

        if number == 1:
            hard = work / "links" / "report-hard.txt"
            if not hard.exists() and not hard.is_symlink():
                return Grade(False, "links/report-hard.txt does not exist.")
            if hard.is_symlink() or not hard.is_file():
                return Grade(False, "links/report-hard.txt is not a hard link.")
            if not original.is_file():
                return Grade(False, "originals/report.txt is missing.")
            a, b = hard.stat(), original.stat()
            if (a.st_ino, a.st_dev) != (b.st_ino, b.st_dev):
                return Grade(False, "links/report-hard.txt is a separate copy, not a hard link.")
            return Grade(True, "links/report-hard.txt is a hard link to originals/report.txt.")

        if number == 2:
            soft = work / "links" / "report-soft.txt"
            if not soft.is_symlink():
                return Grade(False, "links/report-soft.txt is not a symbolic link.")
            target = os.readlink(soft)
            if target != "../originals/report.txt":
                return Grade(False, f"links/report-soft.txt points to '{target}', not '../originals/report.txt'.")
            return Grade(True, "links/report-soft.txt is a symbolic link with the relative target ../originals/report.txt.")

        if number == 3:
            settings = work / "app" / "settings.ini"
            good = work / "app" / "settings.ini.good"
            if settings.is_symlink():
                return Grade(False, "app/settings.ini is still a symbolic link.")
            if not settings.is_file():
                return Grade(False, "app/settings.ini is not a regular file.")
            if settings.read_text(encoding="utf-8", errors="replace") != good.read_text(encoding="utf-8"):
                return Grade(False, "app/settings.ini does not match app/settings.ini.good.")
            return Grade(True, "app/settings.ini is a regular file with the good settings.")

        raise ValueError(f"Unknown task {number}")
