"""Lab: shell navigation, file inspection, system info, and built-in help."""

from __future__ import annotations

import gzip
import os
import random
import shutil
from pathlib import Path

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student
from linux_practice_labs.util import read_text

LAYOUT_ITEMS = [
    ("Host configuration files (for example ssh, hosts, and service configs)", "/etc"),
    ("Variable data that grows over time, such as logs and spool files", "/var"),
    ("Virtual filesystem exposing live kernel and running process information", "/proc"),
    ("Temporary files that may be cleared on reboot", "/tmp"),
]


class NavigationLab(Lab):
    id = "navigation"
    title = "Shell navigation and help"
    topic = "navigation"
    difficulty = "beginner"
    summary = "Move around the filesystem, spot hidden files, inspect file types, check system info, and use man pages."
    skills = ["navigation", "hidden-files", "file-types", "system-info", "filesystem-layout", "help-docs", "break-fix"]
    distro_notes = (
        "pwd, cd, ls, file, uname, man, and /etc/os-release work the same way across "
        "Ubuntu, Debian, RHEL, Rocky, AlmaLinux, Fedora, and SUSE. Minimal container "
        "images may omit man pages or the file utility until installed."
    )
    scenario = (
        "You just logged into an unfamiliar Ubuntu server. Before changing anything, "
        "orient yourself: find a hidden marker, identify mystery file types, inspect "
        "system information, map standard Linux directories, look up documentation, "
        "and trace a broken relative path left in a deployment note."
    )
    root_reason = (
        "This lab creates a temporary workspace owned by your user and records lab "
        "state in /var/lib/linux-practice-labs."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        zones = ["north", "south", "east", "west"]
        zone = rng.choice(zones)
        names = [f"item-{mark}-a.dat", f"item-{mark}-b.txt", f"item-{mark}-c.bin"]
        rng.shuffle(names)
        quiz_order = list(range(len(LAYOUT_ITEMS)))
        rng.shuffle(quiz_order)
        return {
            "token": mark,
            "zone": zone,
            "hidden_name": f".flag-{mark}",
            "gzip_name": names[0],
            "text_name": names[1],
            "script_name": names[2],
            "quiz_order": quiz_order,
            "bad_release": f"rel-{mark}-old",
            "good_release": f"rel-{mark}-live",
            "recovered_token": f"NAV-{mark.upper()}-OK",
        }

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        (work / "answers").mkdir(parents=True)
        shutil.copyfile(self.data_dir / "README.txt", work / "README.txt")

        # Task 1: hidden file under site/<zone>/.flag-<token>
        for z in ("north", "south", "east", "west"):
            zdir = work / "site" / z
            zdir.mkdir(parents=True)
            (zdir / "readme.txt").write_text(f"Sector {z} normal file.\n", encoding="utf-8")
        hidden = work / "site" / ctx.var("zone") / ctx.var("hidden_name")
        hidden.write_text(f"marker={ctx.var('token')}\n", encoding="utf-8")

        # Task 2: three mystery files with misleading extensions
        mystery = work / "mystery"
        mystery.mkdir()
        (mystery / ctx.var("gzip_name")).write_bytes(
            gzip.compress(f"compressed payload {ctx.var('token')}\n".encode("utf-8"))
        )
        (mystery / ctx.var("text_name")).write_text(
            f"Just plain ASCII text for run {ctx.var('token')}.\n", encoding="utf-8"
        )
        (mystery / ctx.var("script_name")).write_text(
            "#!/bin/sh\necho hello\n", encoding="utf-8"
        )

        # Task 4: filesystem layout prompt file in randomized order
        quiz_lines = [
            "Match each description to its standard top-level Linux directory",
            "(/etc, /var, /proc, or /tmp). Write the four paths in this exact",
            "order, one per line, into answers/layout.txt:",
            "",
        ]
        for idx, item_i in enumerate(ctx.var("quiz_order"), start=1):
            desc, _ = LAYOUT_ITEMS[item_i]
            quiz_lines.append(f"{idx}. {desc}")
        (work / "layout-quiz.txt").write_text("\n".join(quiz_lines) + "\n", encoding="utf-8")

        # Task 6: break-and-fix broken relative path in deploy/note.txt
        deploy = work / "deploy"
        deploy.mkdir()
        (deploy / "note.txt").write_text(
            f"The active release token should be at ../releases/{ctx.var('bad_release')}/token.txt\n"
            "If that folder is missing, check what is actually inside ../releases.\n",
            encoding="utf-8",
        )
        good_dir = work / "releases" / ctx.var("good_release")
        good_dir.mkdir(parents=True)
        (good_dir / ".target").write_text(ctx.var("recovered_token") + "\n", encoding="utf-8")

        chown_student(work, ctx.student)

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        return [
            Task(
                1,
                "Find the hidden marker",
                (
                    f"Somewhere inside a subfolder of {work}/site there is a hidden file "
                    f"whose name starts with .flag-. Write its full absolute path to "
                    f"{work}/answers/hidden-path.txt."
                ),
                ["navigation", "hidden-files"],
                "Practice moving between directories with cd, printing paths with pwd, and listing hidden files with ls -la.",
                [
                    "Filenames starting with a dot (.) do not appear in a plain ls.",
                    "Use ls -la on the subdirectories under site/, and pwd to see the full path.",
                    f"Save the single path line to {work}/answers/hidden-path.txt (for example with printf '%s\n' /full/path > {work}/answers/hidden-path.txt).",
                ],
            ),
            Task(
                2,
                "Identify the gzip file",
                (
                    f"Inspect the files in {work}/mystery without trusting their filename extensions. "
                    f"Write only the filename (not the full path) of the gzip-compressed file to "
                    f"{work}/answers/gzip-file.txt."
                ),
                ["file-types"],
                "Practice checking real file types with the file command instead of relying on extensions.",
                [
                    "Linux does not rely on filename extensions to determine a file's type.",
                    f"Run file {work}/mystery/* to inspect every file's actual type.",
                    f"Write just the filename (for example item-xxxx-a.dat) to {work}/answers/gzip-file.txt.",
                ],
            ),
            Task(
                3,
                "Record system information",
                (
                    f"Find this machine's kernel release and OS ID (the ID= value in /etc/os-release). "
                    f"Write two lines to {work}/answers/system.txt: line 1 is the kernel release, "
                    "and line 2 is the OS ID (for example ubuntu)."
                ),
                ["system-info"],
                "Practice checking kernel and distribution details with uname -r and /etc/os-release.",
                [
                    "uname -r prints the kernel release.",
                    "Check /etc/os-release for the line that starts with ID=.",
                    f"Put the kernel release on line 1 and the ID value (without ID= or quotes) on line 2 of {work}/answers/system.txt.",
                ],
            ),
            Task(
                4,
                "Map the Linux filesystem layout",
                (
                    f"Read {work}/layout-quiz.txt and write the matching top-level directory "
                    "(/etc, /var, /proc, or /tmp) for each numbered description, in the same order, "
                    f"one per line, to {work}/answers/layout.txt."
                ),
                ["filesystem-layout"],
                "Practice the standard Linux Filesystem Hierarchy (/etc, /var, /proc, /tmp).",
                [
                    "/etc holds configuration, /var holds variable data like logs, /proc exposes live kernel/process state, and /tmp holds temporary files.",
                    f"Read {work}/layout-quiz.txt carefully because the order of descriptions changes each run.",
                    f"Write exactly four lines to {work}/answers/layout.txt.",
                ],
            ),
            Task(
                5,
                "Use built-in documentation",
                (
                    "Use man (or --help / apropos) to answer two questions, and write the two answers "
                    f"one per line into {work}/answers/docs.txt: "
                    "Line 1: which manual section number covers file formats and conventions (see man man). "
                    "Line 2: which short flag makes ls include entries starting with a dot (see ls --help or man ls)."
                ),
                ["help-docs"],
                "Practice finding answers in man sections, apropos, and --help.",
                [
                    "Run man man and look at the table of manual section numbers.",
                    "Run ls --help or man ls to find the short option for showing all entries including dotfiles.",
                    f"Line 1 should be a single digit and line 2 should be a short flag like -a in {work}/answers/docs.txt.",
                ],
            ),
            Task(
                6,
                "Trace the broken relative path",
                (
                    f"Read {work}/deploy/note.txt. The relative path it names does not exist. "
                    f"Start in {work}/deploy, use relative navigation to find the real release "
                    "directory and the hidden .target file inside it, and write the token inside "
                    f".target to {work}/answers/recovered-token.txt."
                ),
                ["break-fix", "navigation", "hidden-files"],
                "Practice navigating relative paths (..) and checking hidden files when a path in a note is stale.",
                [
                    "From deploy/, .. takes you up to the workspace root, where releases/ lives.",
                    "List releases/ and then run ls -la inside the directory you find there.",
                    f"Copy the token text from .target into {work}/answers/recovered-token.txt.",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        answers = work / "answers"

        if number == 1:
            expected = str((work / "site" / ctx.var("zone") / ctx.var("hidden_name")).resolve())
            got = (read_text(answers / "hidden-path.txt") or "").strip()
            if got != expected:
                return Grade(False, "answers/hidden-path.txt does not contain the absolute path to the hidden .flag- file.")
            return Grade(True, "The hidden marker's absolute path was recorded correctly.")

        if number == 2:
            expected = str(ctx.var("gzip_name"))
            got = (read_text(answers / "gzip-file.txt") or "").strip()
            if got != expected:
                return Grade(False, "answers/gzip-file.txt does not name the gzip-compressed file.")
            return Grade(True, "The gzip-compressed file was identified with file.")

        if number == 3:
            expected_kernel = os.uname().release
            expected_os = _read_os_id()
            lines = [line.strip() for line in (read_text(answers / "system.txt") or "").splitlines() if line.strip()]
            if len(lines) != 2 or lines[0] != expected_kernel or lines[1].lower() != expected_os.lower():
                return Grade(False, "answers/system.txt must contain the kernel release on line 1 and the OS ID on line 2.")
            return Grade(True, "Kernel release and OS ID were recorded correctly.")

        if number == 4:
            expected = [LAYOUT_ITEMS[i][1] for i in ctx.var("quiz_order")]
            lines = [
                line.strip().rstrip("/") or "/"
                for line in (read_text(answers / "layout.txt") or "").splitlines()
                if line.strip()
            ]
            if lines != expected:
                return Grade(False, "answers/layout.txt does not match the directory order in layout-quiz.txt.")
            return Grade(True, "All four standard Linux directories were matched correctly.")

        if number == 5:
            lines = [line.strip() for line in (read_text(answers / "docs.txt") or "").splitlines() if line.strip()]
            if len(lines) != 2 or lines[0] != "5" or lines[1] not in {"-a", "--all"}:
                return Grade(False, "answers/docs.txt does not have manual section 5 on line 1 and -a on line 2.")
            return Grade(True, "Documentation lookup answers are correct.")

        if number == 6:
            expected = str(ctx.var("recovered_token"))
            got = (read_text(answers / "recovered-token.txt") or "").strip()
            if got != expected:
                return Grade(False, "answers/recovered-token.txt does not contain the token from the hidden .target file.")
            return Grade(True, "The stale relative path was traced and the release token recovered.")

        return Grade(False, "Unknown task.")


def _read_os_id() -> str:
    text = read_text(Path("/etc/os-release")) or ""
    for line in text.splitlines():
        if line.startswith("ID="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return "linux"
