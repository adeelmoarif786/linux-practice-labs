"""Lab: finding and managing files."""

from __future__ import annotations

import os
import random
import shutil
import tarfile
from pathlib import Path

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student
from linux_practice_labs.util import read_text, sorted_lines


class FilesLab(Lab):
    id = "files"
    title = "Finding and managing files"
    topic = "files"
    difficulty = "beginner"
    summary = "Find files, follow links, search text, and build archives."
    skills = ["find", "links", "grep", "archives", "break-fix"]
    distro_notes = (
        "On Ubuntu, find, grep, tar, and ln behave as described here. "
        "On some other distributions the default tar options are the same, "
        "but BusyBox systems may ship smaller versions of find and grep."
    )
    scenario = (
        "You are covering the fileserver for a small team. An export went "
        "missing, logs need sorting, and an application config is broken."
    )
    root_reason = (
        "The lab creates a temporary practice directory and later removes only that directory."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        size_kib = rng.choice([8, 12, 16, 20])
        return {
            "token": mark,
            "ledger_name": f"ledger-{mark}.csv",
            "error_token": f"ERR-{mark.upper()}",
            "size_kib": size_kib,
        }

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        token_value = ctx.var("token")
        ledger_name = ctx.var("ledger_name")
        error_token = ctx.var("error_token")
        size_kib = int(ctx.var("size_kib"))

        inbox = work / "inbox" / "2026" / "q4" / "region-west"
        inbox.mkdir(parents=True)
        (inbox / ledger_name).write_text(
            self.data_text("inbox/ledger.csv", token=token_value), encoding="utf-8"
        )
        shutil.copyfile(self.data_dir / "inbox" / "2026" / "q4" / "region-west" / "notes.txt", inbox / "notes.txt")
        shutil.copyfile(self.data_dir / "inbox" / "readme.txt", work / "inbox" / "readme.txt")

        logs = work / "varlog"
        logs.mkdir()
        (logs / "app.log").write_text("x" * (size_kib * 1024 + 50), encoding="utf-8")
        shutil.copyfile(self.data_dir / "varlog" / "small.log", logs / "small.log")
        nested = logs / "archive"
        nested.mkdir()
        (nested / "batch.log").write_text("y" * (size_kib * 1024 + 80), encoding="utf-8")
        shutil.copyfile(self.data_dir / "varlog" / "archive" / "keep.txt", nested / "keep.txt")

        search = work / "logs"
        search.mkdir()
        (search / "web.log").write_text(
            self.data_text("logs/web.log", error_token=error_token), encoding="utf-8"
        )
        (search / "db.log").write_text(
            self.data_text("logs/db.log", error_token=error_token), encoding="utf-8"
        )
        shutil.copyfile(self.data_dir / "logs" / "quiet.log", search / "quiet.log")

        shutil.copytree(self.data_dir / "project", work / "project")

        app = work / "app"
        app.mkdir()
        (app / "config.ini.good").write_text(
            self.data_text("app/config.ini.good", token=token_value), encoding="utf-8"
        )
        os.symlink("missing-config.ini", app / "config.ini")

        (work / "answers").mkdir()
        chown_student(work, ctx.student)

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        ledger = ctx.var("ledger_name")
        size_kib = ctx.var("size_kib")
        error_token = ctx.var("error_token")
        return [
            Task(
                1,
                "Find the ledger",
                (
                    f"A finance export named {ledger} was left somewhere under {work}/inbox. "
                    f"Copy that file to {work}/answers/ledger.csv."
                ),
                ["find"],
                "Practice finding files by name with find, then copying the match.",
                [
                    "The file name is unique. Search under the inbox directory.",
                    "find can print matching paths with -name.",
                    f"Copy the match to {work}/answers/ledger.csv.",
                ],
            ),
            Task(
                2,
                "List large logs",
                (
                    f"Under {work}/varlog, find every file whose name ends in .log and whose "
                    f"size is greater than {size_kib} KiB. Write their paths, relative to "
                    f"{work}/varlog, one per line, sorted, into {work}/answers/large-logs.txt."
                ),
                ["find"],
                "Practice combining find tests for name and size.",
                [
                    "You need both a name test and a size test.",
                    "Relative paths should look like app.log or archive/batch.log.",
                    "Sort the lines before saving them.",
                ],
            ),
            Task(
                3,
                "Create links",
                (
                    f"Create a hard link at {work}/answers/hardlink-ledger.csv that points to "
                    f"{work}/answers/ledger.csv. Also create a symbolic link at "
                    f"{work}/answers/ledger-link whose target is the relative path ledger.csv."
                ),
                ["links"],
                "Practice the difference between hard links and symbolic links.",
                [
                    "A hard link shares the same inode as the original file.",
                    "A symbolic link stores a path, and this task asks for a relative target.",
                    "ln creates hard links; ln -s creates symbolic links.",
                ],
            ),
            Task(
                4,
                "Search application logs",
                (
                    f"Search every file under {work}/logs for the text {error_token}. "
                    f"Write each matching line, and nothing else, to {work}/answers/errors.txt. "
                    "Order does not matter."
                ),
                ["grep"],
                "Practice searching file contents recursively.",
                [
                    "The token appears in more than one log file.",
                    "grep can search a directory tree.",
                    "Save only the matching lines.",
                ],
            ),
            Task(
                5,
                "Archive the project",
                (
                    f"Create a gzip-compressed tar archive at {work}/answers/backup.tar.gz "
                    f"that contains the directory {work}/project and the files inside it."
                ),
                ["archives"],
                "Practice creating a compressed archive of a directory tree.",
                [
                    "The archive must be readable with tar and gzip.",
                    "Include the project directory itself, not only the files beside it.",
                    "tar -czf creates a gzip-compressed archive.",
                ],
            ),
            Task(
                6,
                "Repair the broken config",
                (
                    f"{work}/app/config.ini is a broken symbolic link, so the application "
                    f"cannot read its settings. Make {work}/app/config.ini a readable regular "
                    f"file whose contents match {work}/app/config.ini.good."
                ),
                ["break-fix", "links"],
                "Practice recognising a broken symlink and restoring a usable config file.",
                [
                    "ls -l will show that config.ini points at a missing target.",
                    "The good contents are already in config.ini.good.",
                    "Replace the broken link with a regular file that has those contents.",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        if number == 1:
            source = _find_named(work / "inbox", ctx.var("ledger_name"))
            dest = work / "answers" / "ledger.csv"
            if source is None:
                return Grade(False, "The original ledger file is missing from the lab tree.")
            if not dest.is_file():
                return Grade(False, "answers/ledger.csv is missing.")
            if dest.read_text(encoding="utf-8") != source.read_text(encoding="utf-8"):
                return Grade(False, "answers/ledger.csv does not match the ledger that was left in the inbox.")
            return Grade(True, "The ledger was found and copied.")

        if number == 2:
            report = work / "answers" / "large-logs.txt"
            if not report.is_file():
                return Grade(False, "answers/large-logs.txt is missing.")
            expected = _large_logs(work / "varlog", int(ctx.var("size_kib")))
            got = sorted_lines(report.read_text(encoding="utf-8"))
            if got != expected:
                return Grade(
                    False,
                    "answers/large-logs.txt does not list exactly the .log files larger than the stated size.",
                )
            return Grade(True, "The large log files were listed correctly.")

        if number == 3:
            original = work / "answers" / "ledger.csv"
            hard = work / "answers" / "hardlink-ledger.csv"
            soft = work / "answers" / "ledger-link"
            if not original.is_file():
                return Grade(False, "answers/ledger.csv must exist before the links can be graded.")
            if not hard.exists() or hard.is_symlink():
                return Grade(False, "answers/hardlink-ledger.csv is missing or is not a hard link.")
            if hard.stat().st_ino != original.stat().st_ino or hard.stat().st_dev != original.stat().st_dev:
                return Grade(False, "answers/hardlink-ledger.csv is not a hard link to answers/ledger.csv.")
            if not soft.is_symlink():
                return Grade(False, "answers/ledger-link is not a symbolic link.")
            if os.readlink(soft) != "ledger.csv":
                return Grade(False, "answers/ledger-link does not use the relative target ledger.csv.")
            return Grade(True, "The hard link and symbolic link are both correct.")

        if number == 4:
            report = work / "answers" / "errors.txt"
            if not report.is_file():
                return Grade(False, "answers/errors.txt is missing.")
            expected = _matching_lines(work / "logs", str(ctx.var("error_token")))
            got = sorted_lines(report.read_text(encoding="utf-8"))
            if got != expected:
                return Grade(False, "answers/errors.txt does not contain exactly the matching log lines.")
            return Grade(True, "The matching log lines were collected.")

        if number == 5:
            archive = work / "answers" / "backup.tar.gz"
            if not archive.is_file():
                return Grade(False, "answers/backup.tar.gz is missing.")
            try:
                with tarfile.open(archive, "r:gz") as tar:
                    names = tar.getnames()
            except tarfile.TarError:
                return Grade(False, "answers/backup.tar.gz is not a readable gzip-compressed tar archive.")
            needed = {"project/main.txt", "project/lib.txt"}
            stripped = {_strip_dot(name) for name in names}
            if not needed.issubset(stripped) and not needed.issubset(names):
                # Accept archives that store ./project/... or project/...
                normalised = {name[2:] if name.startswith("./") else name for name in names}
                if not needed.issubset(normalised):
                    return Grade(False, "The archive does not contain the project directory and its files.")
            return Grade(True, "The project archive is present and readable.")

        if number == 6:
            config = work / "app" / "config.ini"
            good = read_text(work / "app" / "config.ini.good")
            if config.is_symlink() or not config.is_file():
                return Grade(False, "app/config.ini is still missing or is still a symbolic link.")
            if good is None or config.read_text(encoding="utf-8") != good:
                return Grade(False, "app/config.ini does not contain the expected settings.")
            return Grade(True, "The application config is a readable regular file again.")

        return Grade(False, "Unknown task.")


def _find_named(root: Path, name: str) -> Path | None:
    if not root.exists():
        return None
    for path in root.rglob(name):
        if path.is_file():
            return path
    return None


def _large_logs(root: Path, size_kib: int) -> list[str]:
    matches = []
    threshold = size_kib * 1024
    if not root.exists():
        return []
    for path in root.rglob("*.log"):
        if path.is_file() and path.stat().st_size > threshold:
            matches.append(str(path.relative_to(root)))
    return sorted(matches)


def _matching_lines(root: Path, needle: str) -> list[str]:
    lines: list[str] = []
    if not root.exists():
        return []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        text = read_text(path) or ""
        for line in text.splitlines():
            if needle in line:
                lines.append(line.strip())
    return sorted(lines)


def _strip_dot(name: str) -> str:
    return name[2:] if name.startswith("./") else name
