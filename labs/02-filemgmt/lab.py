"""Lab: creating, copying, moving, renaming, and removing files and directories."""

from __future__ import annotations

import random
import shutil
from pathlib import Path

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student
from linux_practice_labs.util import read_text


class FileMgmtLab(Lab):
    id = "filemgmt"
    title = "Creating and managing files"
    topic = "filemgmt"
    difficulty = "beginner"
    summary = "Create directory trees, copy and move files with globs, clean up, and handle tricky filenames."
    skills = ["mkdir", "touch", "cp", "mv", "globs", "rm", "quoting", "break-fix"]
    distro_notes = (
        "mkdir, touch, cp, mv, rm, rmdir, and shell globbing behave identically across "
        "Ubuntu, Debian, RHEL, Fedora, and SUSE because they come from GNU coreutils "
        "and bash. On BusyBox systems, some long flags such as --parents are omitted."
    )
    scenario = (
        "A project release directory needs to be assembled from templates and staging "
        "files. Old temporary files and an empty folder must be removed, and two tricky "
        "filenames (one with spaces, one starting with a dash) are holding up cleanup."
    )
    root_reason = (
        "This lab creates a temporary workspace owned by your user and records lab "
        "state in /var/lib/linux-practice-labs."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "ver": f"v1-{mark}",
            "tpl_name": f"skel-{mark}",
            "draft_name": f"draft-{mark}.txt",
            "keep_name": f"keep-{mark}.txt",
            "obsolete_dir": f"obsolete-{mark}",
            "space_file": f"quarterly report {mark}.txt",
            "dash_file": f"-bad-{mark}.log",
            "good_log": f"good-{mark}.log",
        }

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        mark = ctx.var("token")
        shutil.copyfile(self.data_dir / "README.txt", work / "README.txt")

        # Task 2: template directory tree to copy recursively
        tpl = work / "templates" / ctx.var("tpl_name")
        (tpl / "sub").mkdir(parents=True)
        (tpl / "manifest.txt").write_text(f"template={mark}\n", encoding="utf-8")
        (tpl / "sub" / "defaults.cfg").write_text(f"retries=3\nrun={mark}\n", encoding="utf-8")

        # Task 3: staging files for globbing and renaming
        staging = work / "staging"
        staging.mkdir()
        for i in (1, 2, 3):
            (staging / f"app-{i}.conf").write_text(f"service={i}\ntoken={mark}\n", encoding="utf-8")
        (staging / "app-10.conf").write_text("two-digit stays in staging\n", encoding="utf-8")
        (staging / "app-1.bak").write_text("backup stays in staging\n", encoding="utf-8")
        (staging / ctx.var("draft_name")).write_text(f"Release notes for {mark}\n", encoding="utf-8")

        # Task 4: cleanup directory with .tmp files, a keep file, and an empty directory
        cleanup = work / "cleanup"
        (cleanup / ctx.var("obsolete_dir")).mkdir(parents=True)
        for name in ("a.tmp", "b.tmp", f"cache-{mark}.tmp"):
            (cleanup / name).write_text("temporary scratch\n", encoding="utf-8")
        (cleanup / ctx.var("keep_name")).write_text(f"important data {mark}\n", encoding="utf-8")

        # Tasks 5 & 6: tricky filenames (spaces and leading dash)
        tricky = work / "tricky"
        tricky.mkdir()
        (tricky / ctx.var("space_file")).write_text(f"Q4 summary {mark}\n", encoding="utf-8")
        (tricky / ctx.var("dash_file")).write_text("stuck log file\n", encoding="utf-8")
        (tricky / ctx.var("good_log")).write_text(f"keep this log {mark}\n", encoding="utf-8")

        chown_student(work, ctx.student)

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        ver = ctx.var("ver")
        rel = work / "release" / ver
        return [
            Task(
                1,
                "Create a nested directory tree and marker file",
                (
                    f"Create the directories {rel}/bin, {rel}/config, and {rel}/logs, "
                    f"and create an empty file at {rel}/config/.keep."
                ),
                ["mkdir", "touch"],
                "Practice creating nested directories with mkdir -p and empty files with touch.",
                [
                    "mkdir -p creates parent directories as needed without failing if they exist.",
                    f"You can create all three subdirectories under {rel} in one command.",
                    f"Use touch {rel}/config/.keep to create the empty hidden marker.",
                ],
            ),
            Task(
                2,
                "Copy a directory tree",
                (
                    f"Copy the entire directory {work}/templates/{ctx.var('tpl_name')} "
                    f"(including subdirectories and files) to {rel}/{ctx.var('tpl_name')}. "
                    "Leave the original template intact."
                ),
                ["cp"],
                "Practice copying directories recursively with cp -r.",
                [
                    "Plain cp refuses to copy directories without a recursive flag.",
                    "Use cp -r (or cp -a) to copy a directory and everything inside it.",
                    f"Check that both {work}/templates/{ctx.var('tpl_name')} and {rel}/{ctx.var('tpl_name')}/sub/defaults.cfg exist.",
                ],
            ),
            Task(
                3,
                "Move and rename files with globs",
                (
                    f"Move every single-digit app-?.conf file from {work}/staging into {rel}/config/ "
                    "(leaving app-10.conf and app-1.bak in staging). Also move and rename "
                    f"{work}/staging/{ctx.var('draft_name')} to {rel}/README.txt."
                ),
                ["mv", "globs"],
                "Practice shell globs (? vs *) and moving or renaming files with mv.",
                [
                    "The ? glob matches exactly one character, whereas * matches any number of characters.",
                    f"Run mv {work}/staging/app-?.conf {rel}/config/ so app-10.conf stays behind.",
                    f"Run mv {work}/staging/{ctx.var('draft_name')} {rel}/README.txt.",
                ],
            ),
            Task(
                4,
                "Remove temporary files and an empty directory",
                (
                    f"Delete all *.tmp files inside {work}/cleanup while keeping {ctx.var('keep_name')}. "
                    f"Also remove the empty directory {work}/cleanup/{ctx.var('obsolete_dir')}."
                ),
                ["rm", "globs"],
                "Practice removing files with rm and empty directories with rmdir.",
                [
                    f"Use rm {work}/cleanup/*.tmp to remove only the temporary files.",
                    f"rmdir removes an empty directory safely without touching non-empty folders.",
                    f"Confirm {work}/cleanup/{ctx.var('keep_name')} is still present.",
                ],
            ),
            Task(
                5,
                "Move a filename containing spaces",
                (
                    f"Move and rename {work}/tricky/'{ctx.var('space_file')}' to "
                    f"{rel}/quarterly-report.txt without changing its contents."
                ),
                ["quoting", "mv"],
                "Practice quoting filenames that contain spaces.",
                [
                    "Without quotes or backslash escapes, the shell splits a filename with spaces into separate arguments.",
                    f'Wrap the path in single or double quotes: mv "{work}/tricky/' + ctx.var('space_file') + '" ...',
                    f"Make sure the destination is {rel}/quarterly-report.txt.",
                ],
            ),
            Task(
                6,
                "Remove a dash-prefixed file blocking cleanup",
                (
                    f"A broken script left {work}/tricky/{ctx.var('dash_file')}, which causes plain "
                    "rm to treat the filename as an option flag. Remove that file while keeping "
                    f"{work}/tricky/{ctx.var('good_log')} intact."
                ),
                ["break-fix", "rm", "quoting"],
                "Practice handling filenames that start with a dash using -- or a ./ prefix.",
                [
                    "Commands interpret arguments starting with - as flags unless you stop option parsing or prefix a path.",
                    f"Use rm -- {work}/tricky/{ctx.var('dash_file')} (or from tricky/, rm ./{ctx.var('dash_file')}).",
                    f"Do not remove {ctx.var('good_log')}.",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        ver = ctx.var("ver")
        rel = work / "release" / ver
        mark = ctx.var("token")

        if number == 1:
            for sub in ("bin", "config", "logs"):
                if not (rel / sub).is_dir():
                    return Grade(False, f"{rel}/{sub} does not exist as a directory.")
            keep = rel / "config" / ".keep"
            if not keep.is_file() or keep.stat().st_size != 0:
                return Grade(False, f"{keep} is missing or is not an empty file.")
            return Grade(True, "Nested directories and empty .keep marker are in place.")

        if number == 2:
            src = work / "templates" / ctx.var("tpl_name")
            dst = rel / ctx.var("tpl_name")
            if not (src / "sub" / "defaults.cfg").is_file():
                return Grade(False, "The original template directory was removed or altered.")
            if read_text(dst / "manifest.txt") != read_text(src / "manifest.txt"):
                return Grade(False, f"{dst}/manifest.txt is missing or does not match the template.")
            if read_text(dst / "sub" / "defaults.cfg") != read_text(src / "sub" / "defaults.cfg"):
                return Grade(False, f"{dst}/sub/defaults.cfg is missing or does not match the template.")
            return Grade(True, "The template directory tree was copied recursively.")

        if number == 3:
            staging = work / "staging"
            for i in (1, 2, 3):
                if not (rel / "config" / f"app-{i}.conf").is_file():
                    return Grade(False, f"app-{i}.conf is not in {rel}/config/.")
                if (staging / f"app-{i}.conf").exists():
                    return Grade(False, f"app-{i}.conf was copied instead of moved from staging/.")
            if not (staging / "app-10.conf").is_file() or not (staging / "app-1.bak").is_file():
                return Grade(False, "app-10.conf and app-1.bak should remain in staging/.")
            readme = rel / "README.txt"
            if (staging / ctx.var("draft_name")).exists() or (read_text(readme) or "").strip() != f"Release notes for {mark}":
                return Grade(False, f"{ctx.var('draft_name')} was not moved and renamed to {readme}.")
            return Grade(True, "Globbed config files were moved and the draft was renamed.")

        if number == 4:
            cleanup = work / "cleanup"
            if list(cleanup.glob("*.tmp")):
                return Grade(False, "One or more *.tmp files are still in cleanup/.")
            if not (cleanup / ctx.var("keep_name")).is_file():
                return Grade(False, f"{ctx.var('keep_name')} was deleted by mistake.")
            if (cleanup / ctx.var("obsolete_dir")).exists():
                return Grade(False, f"Empty directory {ctx.var('obsolete_dir')} still exists.")
            return Grade(True, "Temporary files and the empty directory were removed safely.")

        if number == 5:
            src = work / "tricky" / ctx.var("space_file")
            dst = rel / "quarterly-report.txt"
            if src.exists():
                return Grade(False, "The original space-named file is still in tricky/.")
            if (read_text(dst) or "").strip() != f"Q4 summary {mark}":
                return Grade(False, f"{dst} is missing or its contents do not match.")
            return Grade(True, "The filename with spaces was moved and renamed cleanly.")

        if number == 6:
            bad = work / "tricky" / ctx.var("dash_file")
            good = work / "tricky" / ctx.var("good_log")
            if bad.exists():
                return Grade(False, f"{bad.name} still exists in tricky/.")
            if not good.is_file():
                return Grade(False, f"{good.name} was removed by mistake.")
            return Grade(True, "The dash-prefixed file was removed without touching the good log.")

        return Grade(False, "Unknown task.")
