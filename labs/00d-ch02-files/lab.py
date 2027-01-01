"""Chapter 2 Guided Exercise: Managing Files Using Command-line Tools."""

from __future__ import annotations

import os
import pwd
import random
from pathlib import Path
from typing import Any

from linux_practice_labs.labs.base import Grade, Lab, LabContext, Task, chown_student, token


def _is_dir(path: Path) -> bool:
    return path.is_dir() and not path.is_symlink()


def _is_file(path: Path) -> bool:
    return path.is_file() and not path.is_symlink()


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


class Ch02FilesGuidedLab(Lab):
    id = "ch02-files"
    kind = "guided"
    title = "Guided Exercise: Managing Files Using Command-line Tools"
    topic = "ch02-files"
    difficulty = "beginner"
    summary = "Create, copy, move, rename, and remove files and directories by following the Chapter 2 steps."
    skills = [
        "creating directories and files (mkdir -p, touch)",
        "copying files and directories (cp, cp -r)",
        "moving and renaming with globs (mv, ?)",
        "removing files and empty directories (rm, rmdir)",
    ]
    distro_notes = (
        "mkdir, touch, cp, mv, rm, and rmdir behave the same on Ubuntu, Debian, "
        "RHEL, Fedora, SUSE, and Arch."
    )
    scenario = (
        "Follow the Chapter 2 guided exercise 'Managing Files Using Command-line Tools' "
        "in your study notes. The steps use the practice files in this workspace."
    )

    def make_variables(self, rng: random.Random) -> dict[str, Any]:
        return {"token": token(rng, 4)}

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        mark = ctx.var("token")
        (work / "README.txt").write_text(self.data_text("README.txt", workdir=work), encoding="utf-8")

        source = work / "source"
        source.mkdir()
        (source / "welcome.txt").write_text(f"welcome {mark}\n", encoding="utf-8")

        kit = work / "templates" / "kit"
        (kit / "sub").mkdir(parents=True)
        (kit / "info.txt").write_text(f"kit {mark}\n", encoding="utf-8")
        (kit / "sub" / "item.txt").write_text(f"item {mark}\n", encoding="utf-8")

        staging = work / "staging"
        staging.mkdir()
        for name in ("note-1.txt", "note-2.txt", "note-10.txt"):
            (staging / name).write_text(f"{name} {mark}\n", encoding="utf-8")

        trash = work / "trash"
        (trash / "obsolete").mkdir(parents=True)
        (trash / "old.tmp").write_text("temporary\n", encoding="utf-8")
        (trash / "keep.txt").write_text(f"keep {mark}\n", encoding="utf-8")

        chown_student(work, ctx.student)

        home = Path(pwd.getpwnam(ctx.student).pw_dir)
        link = home / "ch02-files"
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
                title="Create directories and an empty file",
                prompt=(
                    f"Create {work}/practice/docs and {work}/practice/notes, "
                    f"then create the empty file {work}/practice/docs/.keep."
                ),
                skills=["creating directories and files (mkdir -p, touch)"],
                practice="Practise mkdir -p for nested directories and touch for empty files.",
                hints=[
                    "mkdir -p creates parent directories too.",
                    "Run: mkdir -p practice/docs practice/notes && touch practice/docs/.keep",
                ],
            ),
            Task(
                number=2,
                title="Copy a file and a directory",
                prompt=(
                    f"Copy {work}/source/welcome.txt to {work}/practice/docs/welcome.txt. "
                    f"Copy the directory {work}/templates/kit with everything inside it to {work}/practice/kit. "
                    "Leave the originals in place."
                ),
                skills=["copying files and directories (cp, cp -r)"],
                practice="Practise cp for files and cp -r for directories.",
                hints=[
                    "Plain cp does not copy directories; add -r.",
                    "Run: cp source/welcome.txt practice/docs/welcome.txt && cp -r templates/kit practice/kit",
                ],
            ),
            Task(
                number=3,
                title="Move files with a glob and rename a file",
                prompt=(
                    f"Move note-1.txt and note-2.txt from {work}/staging to {work}/practice/notes, "
                    f"leaving note-10.txt in staging. Then rename {work}/practice/docs/welcome.txt "
                    f"to {work}/practice/docs/hello.txt."
                ),
                skills=["moving and renaming with globs (mv, ?)"],
                practice="Practise mv with the ? glob, which matches exactly one character.",
                hints=[
                    "note-?.txt matches note-1.txt and note-2.txt but not note-10.txt.",
                    "Run: mv staging/note-?.txt practice/notes/ && mv practice/docs/welcome.txt practice/docs/hello.txt",
                ],
            ),
            Task(
                number=4,
                title="Remove a file and an empty directory",
                prompt=(
                    f"Delete {work}/trash/old.tmp and keep {work}/trash/keep.txt. "
                    f"Remove the empty directory {work}/trash/obsolete."
                ),
                skills=["removing files and empty directories (rm, rmdir)"],
                practice="Practise rm for files and rmdir for empty directories.",
                hints=[
                    "rmdir removes only an empty directory.",
                    "Run: rm trash/old.tmp && rmdir trash/obsolete",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        mark = ctx.var("token")
        practice = work / "practice"

        if number == 1:
            missing = [
                str(p.relative_to(work))
                for p in (practice / "docs", practice / "notes")
                if not _is_dir(p)
            ]
            if missing:
                return Grade(False, "Missing directories: " + ", ".join(missing))
            keep = practice / "docs" / ".keep"
            if not _is_file(keep):
                return Grade(False, "practice/docs/.keep does not exist.")
            if keep.stat().st_size != 0:
                return Grade(False, "practice/docs/.keep is not empty.")
            return Grade(True, "practice/docs, practice/notes, and practice/docs/.keep are in place.")

        if number == 2:
            copied = practice / "docs" / "welcome.txt"
            renamed = practice / "docs" / "hello.txt"
            target = copied if _is_file(copied) else renamed
            if not _is_file(target) or _text(target) != f"welcome {mark}\n":
                return Grade(False, "practice/docs does not contain a copy of source/welcome.txt.")
            if not _is_file(work / "source" / "welcome.txt"):
                return Grade(False, "source/welcome.txt is missing; copying must leave the original.")
            kit = practice / "kit"
            if not _is_dir(kit) or not _is_file(kit / "info.txt") or not _is_file(kit / "sub" / "item.txt"):
                return Grade(False, "practice/kit is not a full copy of templates/kit.")
            if _text(kit / "sub" / "item.txt") != f"item {mark}\n":
                return Grade(False, "practice/kit/sub/item.txt does not match the template.")
            if not _is_file(work / "templates" / "kit" / "sub" / "item.txt"):
                return Grade(False, "templates/kit is missing; copying must leave the original.")
            return Grade(True, "The file and the directory were copied, and the originals are intact.")

        if number == 3:
            notes = practice / "notes"
            for name in ("note-1.txt", "note-2.txt"):
                if not _is_file(notes / name):
                    return Grade(False, f"practice/notes/{name} is missing.")
                if (work / "staging" / name).exists():
                    return Grade(False, f"staging/{name} was copied, not moved.")
            if not _is_file(work / "staging" / "note-10.txt"):
                return Grade(False, "staging/note-10.txt should stay in staging.")
            if (notes / "note-10.txt").exists():
                return Grade(False, "note-10.txt was moved; only single-character names match note-?.txt.")
            if not _is_file(practice / "docs" / "hello.txt"):
                return Grade(False, "practice/docs/hello.txt is missing.")
            if (practice / "docs" / "welcome.txt").exists():
                return Grade(False, "practice/docs/welcome.txt still exists; it should be renamed.")
            return Grade(True, "The matching notes were moved and welcome.txt was renamed to hello.txt.")

        if number == 4:
            if (work / "trash" / "old.tmp").exists():
                return Grade(False, "trash/old.tmp still exists.")
            if not _is_file(work / "trash" / "keep.txt"):
                return Grade(False, "trash/keep.txt is missing; only old.tmp should be deleted.")
            if (work / "trash" / "obsolete").exists():
                return Grade(False, "trash/obsolete still exists.")
            return Grade(True, "old.tmp and the empty obsolete directory were removed.")

        raise ValueError(f"Unknown task {number}")
